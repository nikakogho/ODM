"""Substitute only the TECHNIC harness stock in the earlier height and price checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import fit_budget as previous

ROOT,cents = previous.ROOT,previous.cents
OUTPUT = 'project/technic-budget.json'


def report():
    paths = ['project/'+name+'.json' for name in
             ('technic-inputs','fit-budget','harness-height','budget-preferences')]
    raw = {k:(ROOT/k).read_bytes() for k in paths+['scripts/technic_budget.py']}
    spec,old,heights,prefs = [json.loads(raw[k]) for k in paths]
    if old!=previous.report() or old['comparisonUsd']!=prefs['preferredTotal']:
        raise ValueError('Changed comparison or preference')
    sizes = spec['sizes']
    limits = {k:[v*10 for v in x['statureCm']] for k,x in sizes.items()}
    ref = heights['charts']['expert']
    if limits!=ref['limits_mm'] or len({cents(s['usd']) for s in sizes.values()})!=1:
        raise ValueError('Recompute subsets for changed stature intervals or prices')
    rows = []
    for base in old['rows']:
        if base['family']!='EXPERT':
            continue
        best = ref['best'][str(base['count'])]
        if best['subsets']!=[base['sizes']] or best['excluded_n']!=base['outside']:
            raise ValueError('Different size coverage')
        selected = base['sizes']
        stock = sum(cents(sizes[k]['usd']) for k in selected)
        savings = cents(base['stockUsd'])-stock
        new = cents(base['listedNewUsd'])-savings
        with_hold = cents(base['withHoldingNewUsd'])-savings
        paid = cents(old['paidUsd'])
        total = paid+with_hold
        rows.append(dict(rope=base['rope'],family='TECHNIC',sizes=selected,count=len(selected),
            outside=best['excluded_n'],unresolved=best['unresolved_n'],
            wornGrams={k:sizes[k]['grams'] for k in selected},
            stockUsd=stock/100,savedVsExpertUsd=savings/100,
            listedNewUsd=new/100,listedWithPaidUsd=(new+paid)/100,
            withHoldingNewUsd=with_hold/100,withHoldingPaidUsd=total/100,
            holdingRoomUsd=(cents(prefs['preferredTotal'])-total)/100,
            stretchRoomUsd=(cents(prefs['stretchTotal'])-total)/100))
    return dict(sources={k:sha256(v).hexdigest() for k,v in raw.items()},
                checked=spec['checked'],otherPricesChecked=old['checked'],paidUsd=old['paidUsd'],
                rows=rows,installedKg=None,completeNewUsd=None,completeProjectUsd=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
