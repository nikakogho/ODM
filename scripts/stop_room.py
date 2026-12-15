"""Compare service brake pairs without transferring the price or weight of a holding pair."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from scripts import technic_budget as tech

ROOT, cents = tech.ROOT, tech.cents
OUTPUT = 'project/stop-room.json'


def report():
    files = ['project/'+key+'.json' for key in
             ('stop-room-inputs','technic-budget','fit-budget','joint-inputs','joint-cost',
              'basket-limits','line-inventory','stop-cost','budget-preferences')]
    raw = {k:(ROOT/k).read_bytes() for k in files+['scripts/stop_room.py']}
    spec,stock,old,inputs,joint,basket,line,stop,prefs = (json.loads(raw[f]) for f in files)
    if stock!=tech.report() or not prefs['includesPastSpending']:
        raise ValueError('Review changed stock or cost basis')
    trial = basket['trialKg']
    inventory = line['inventory']
    expert, = [r for r in old['rows'] if r['family']=='EXPERT' and r['count']==1 and r['rope']=='regular']
    delta = (stock['rows'][0]['wornGrams']['M/L']-expert['wornGrams']['M/L'])/1000
    base = round(joint['allowanceCaseKg']+delta,6)
    low = round(joint['partialOverKg']+delta,8)
    lower = round(inventory['allBelowKg']+delta,6)
    upper = round(base-lower,6)
    f = basket['fixedKg']
    mass = dict(drivePair=2*inputs['actuator']['grams']/1000,power=f['power'],
                electronics=f['controller']+f['other'],support=basket['supportKg'],
                line=round(basket['lineKg']+inventory['extraKg'],6),
                limiterPair=basket['groups']['limiter']['kg'][0],
                harness=stock['rows'][0]['wornGrams']['M/L']/1000)
    if (round(sum(mass.values()),6)!=base or inventory['availableM']!=joint['carriedM']
            or trial!=30 or inventory['allBelowKg']!=7.01):
        raise ValueError('Reconcile mass split')
    windows = []
    for r in stop['runs']:
        if r['kg']!=120 or not r['numerical']:
            continue
        for side,item in r['sides'].items():
            w, = [x for x in item['gaps'] if x['ms']==50 and x['comparisonNm']==40]
            windows.append(dict(dt=r['dt'],side=side,startS=w['startAfterS'],
                                workJ=w['workJ'],angleRad=w['angleRad']))
    if len(windows)!=4:
        raise ValueError('Review original interruption traces')
    fx = inputs['fx']
    examples = []
    for item in spec['examples']:
        pair = cents(2*Decimal(str(item['unitEur']))*Decimal(fx['usdPerEur']))
        torque = item['serviceNm']
        gaps = [w['workJ']-torque*w['angleRad'] for w in windows]
        costs = []
        for row in stock['rows']:
            new = cents(row['listedNewUsd'])+pair
            total = new+cents(stock['paidUsd'])
            costs.append(dict(rope=row['rope'],count=row['count'],newUsd=new/100,totalUsd=total/100,
                              preferredRoomUsd=(cents(prefs['preferredTotal'])-total)/100,
                              stretchRoomUsd=(cents(prefs['stretchTotal'])-total)/100))
        weights = {}
        for source in ('catalogue','listing'):
            kg = 2*item[source+'Kg']
            weights[source] = dict(pairKg=kg,partialKg=round(base+kg,6),
                                   partialOverKg=round(low+kg,8),roomKg=round(trial-base-kg,6),
                                   upperRoomKg=round(trial-inventory['allBelowKg']-upper-kg,6))
        examples.append(dict(name=item['name'],serviceNm=torque,pairUsd=pair/100,
                             gapsJ=gaps,weights=weights,costs=costs))
    return dict(sources={key:sha256(data).hexdigest() for key,data in raw.items()},
                checked=spec['checked'],fx=fx,paidUsd=stock['paidUsd'],trialKg=trial,
                carriedKg=mass,baseKg=base,lowerKg=lower,upperKg=upper,
                lowerRoomKg=round(inventory['allBelowKg']-lower,6),
                baseRoomKg=round(trial-base,6),baseOverKg=low,windows=windows,examples=examples,
                installedKg=None,siteKg=None,protectionUsd=None,completeNewUsd=None,
                completeProjectUsd=None,verifiedStop=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
