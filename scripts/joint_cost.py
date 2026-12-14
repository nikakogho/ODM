"""Compare published catalogue conditions against recorded virtual motion and costs."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from math import pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/joint-cost.json'
INPUTS = ('joint-inputs','stance-return','geared-screen','line-inventory','basket-limits',
          'budget','drive-prices')


def cents(n):
    return int((Decimal(str(n))*100).quantize(Decimal(1),rounding=ROUND_HALF_UP))


def report():
    paths = ['scripts/joint_cost.py']+['project/'+key+'.json' for key in INPUTS]
    raw = {k:(ROOT/k).read_bytes() for k in paths}
    src = {k:sha256(v).hexdigest() for k,v in raw.items()}
    spec,motion,geared,inventory,basket,budget,prices = (json.loads(raw[k]) for k in paths[1:])
    a,pack,fx,stock = (spec[k] for k in ('actuator','pack','fx','longStock'))
    pair = cents(2*a['unitCny']*Decimal(fx['usdPerEur'])/Decimal(fx['cnyPerEur']))
    line = inventory['inventory']
    length = stock['feet']*.3048
    baseline, = [r for r in prices['stock'] if r['harness']=='EXPERT' and r['count']==1]
    harness = cents(baseline['harnessAndLineUsd'])-cents(prices['ropeUsd'])
    limiters = cents(prices['limiterPairUsd'])
    paid,goal = cents(budget['paid']),cents(budget['target'])
    if not (line['stockM']<line['availableM']<=min(2*line['stockM'],length)
            and prices['ropeUsd']==line['stockUsd'] and prices['paidUsd']==budget['paid']):
        raise ValueError('Recheck scope')
    common = harness+limiters+pair+cents(pack['usd'])
    rows = {}
    for key,rope in [('twoShort',2*cents(line['stockUsd'])),('regular',cents(stock['regularUsd'])),
                     ('sale',cents(stock['saleUsd']))]:
        extra = common+rope
        room = goal-paid-extra
        rows[key] = dict(ropeUsd=rope/100,newUsd=extra/100,withPaidUsd=(paid+extra)/100,
                         roomUsd=room/100,roomAfterBrakeExampleUsd=(room-cents(prices['brakePairUsd']))/100,
                         roomBeforeLimiterAndBrakeUsd=(room+limiters)/100)
    # Replace only the power allowance. The electronics and limiter allowances remain.
    kept = round(geared['keptKg']+line['extraKg']-basket['fixedKg']['power'],6)
    pack_floor = pack['overLb']*.45359237
    low = kept+pack_floor+2*(a['grams']-a['toleranceG'])/1000
    assumed = kept+2*a['grams']/1000+basket['fixedKg']['power']
    radius,tail = geared['loads']['radiusM'],geared['loads']['tailN']
    loads = []
    for r in motion['runs']:
        if r['method']!='sample':
            continue
        if r['stop'] or r['end']!=24 or r['gearKg']!=30:
            raise ValueError('Recheck coverage')
        s = r['stats']
        # All observed pulls are nonnegative. Include zero for a conservative absolute bound.
        bound = max(tail,abs(s['maxPullN']-tail))*radius
        loads.append(dict(kg=r['kg'],dt=r['dt'],seconds=r['end'],lineNm=bound,
                          rpm=s['maxSpeed']*30/(pi*radius),modelWh=r['packJ']/3600))
    return dict(sources=src,checked=spec['checked'],pairUsd=pair/100,packUsd=pack['usd'],
                paidUsd=paid/100,harnessUsd=harness/100,limitersUsd=limiters/100,
                longStockM=round(length,4),carriedM=line['availableM'],rows=rows,
                retainedKg=kept,partialOverKg=round(low,8),allowanceCaseKg=round(assumed,6),
                runs=loads,installedKg=None,additionalUsd=None,totalUsd=None,compatible=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    with parser.parse_args().output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(report(),stream,indent=2,allow_nan=False)
        stream.write('\n')
