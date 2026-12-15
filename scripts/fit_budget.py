"""Compare archived height exclusions and partial costs on the same inventory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import joint_cost as joint, stop_cost as stop

ROOT, cents = joint.ROOT, joint.cents
OUTPUT = 'project/fit-budget.json'


def report():
    files = ['project/'+key+'.json' for key in
             ('budget','drive-prices','basket-limits','joint-cost','stop-cost')]
    raw = {k:(ROOT/k).read_bytes() for k in files+['scripts/fit_budget.py']}
    budget,prices,basket,base,brakes = (json.loads(raw[k]) for k in files)
    if base!=joint.report() or brakes['sources']!=stop.sources():
        raise ValueError('Check archived prices')
    paid,goal = cents(budget['paid']),cents(budget['target'])
    static = brakes['options']['staticExample']
    rows = []
    for key,line in base['rows'].items():
        # Remove only the M/L price. Preserve two drives, one pack, two limiters and line.
        fixed = cents(line['newUsd'])-cents(base['harnessUsd'])
        if fixed!=sum(cents(x) for x in (base['pairUsd'],base['packUsd'],
                                        base['limitersUsd'],line['ropeUsd'])):
            raise ValueError('Inconsistent scope')
        holding = cents(static['prices'][key]['pairUsd'])
        for item in prices['stock']:
            label,n = item['harness'],item['count']
            sizes, = item['sizes']
            ref, = [r for r in basket['stock'] if r['harness']==label and r['count']==n]
            if len(sizes)!=n or set(sizes)!=set(ref['wornGrams']) or item['outside']!=ref['outside']:
                raise ValueError('Different size comparison')
            # Charge for all sizes once. Only one is worn, and some sizes lack weights.
            stock = cents(item['harnessAndLineUsd'])-cents(prices['ropeUsd'])
            extra = fixed+stock
            rows.append(dict(rope=key,family=label,sizes=sizes,count=n,outside=item['outside'],
                wornGrams=ref['wornGrams'],stockUsd=stock/100,listedNewUsd=extra/100,
                listedWithPaidUsd=(extra+paid)/100,roomUsd=(goal-paid-extra)/100,
                withHoldingNewUsd=(extra+holding)/100,withHoldingPaidUsd=(extra+holding+paid)/100,
                holdingRoomUsd=(goal-paid-extra-holding)/100,
                beforeDriveAndStopUsd=(goal-paid-extra+cents(base['pairUsd']))/100,
                beforeDriveWithHoldingUsd=(goal-paid-extra-holding+cents(base['pairUsd']))/100))
    return dict(sources={k:sha256(v).hexdigest() for k,v in raw.items()},checked=base['checked'],
                paidUsd=paid/100,comparisonUsd=goal/100,rows=rows,
                completeNewUsd=None,completeProjectUsd=None,installedKg=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
