"""Compute remaining cost and worn mass before any custom harness is included."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import stop_room as stop

ROOT,cents = stop.ROOT,stop.cents
OUTPUT = 'project/harness-room.json'


def mass(row,upper,lower):
    kg = row['pairKg']
    return dict(pairKg=kg,partialKg=round(upper+lower+kg,6),
                upperRoomKg=round(22.99-upper-kg,6),lowerRoomKg=round(7.01-lower,6),
                roomKg=round(30-upper-lower-kg,6))


def cost(base,pair,paid,goal,stretch,drive):
    if pair is None:
        return dict(newUsd=None,withPaidUsd=None,preferredRoomUsd=None,stretchRoomUsd=None,
                    withoutDriveUsd=None)
    new = base+pair
    subtotal = new+paid
    return dict(newUsd=new/100,withPaidUsd=subtotal/100,preferredRoomUsd=(goal-subtotal)/100,
                stretchRoomUsd=(stretch-subtotal)/100,withoutDriveUsd=(subtotal-drive)/100)


def report():
    names = ['budget','budget-preferences','joint-cost','line-inventory','fit-budget',
             'technic-budget','stop-cost','stop-inputs','stop-room']
    paths = ['project/'+name+'.json' for name in names]
    raw = {p:(ROOT/p).read_bytes() for p in paths+['scripts/harness_room.py']}
    budget,prefs,joint,line,fit,tech,brakes,spec,room = (json.loads(raw[p]) for p in paths)
    if room!=stop.report() or room['paidUsd']!=budget['paid'] or not prefs['includesPastSpending']:
        raise ValueError('Reconcile prior costs')
    paid,goal,stretch = map(cents,[budget['paid'],prefs['preferredTotal'],prefs['stretchTotal']])
    carried = dict(room['carriedKg'])
    worn = carried.pop('harness')
    lower = round(room['lowerKg']-worn,6)
    upper = room['upperKg']
    if (room['trialKg']!=30 or line['inventory']['allBelowKg']!=7.01 or
            round(sum(carried.values()),6)!=round(lower+upper,6) or
            worn!=tech['rows'][0]['wornGrams']['M/L']/1000):
        raise ValueError('Reconcile single worn harness and mass split')

    # The three rope prices each cover the same 50 m worn inventory.
    stock = tech['rows']+fit['rows']
    drive = cents(joint['pairUsd'])
    base = {}
    for key,line_price in joint['rows'].items():
        fixed = drive+sum(cents(x) for x in (joint['packUsd'],joint['limitersUsd'],line_price['ropeUsd']))
        variants = [r for r in stock if r['rope']==key]
        if not variants or any(cents(r['listedNewUsd'])-cents(r['stockUsd'])!=fixed or
                               cents(r['listedWithPaidUsd'])-cents(r['stockUsd'])!=fixed+paid
                               for r in variants):
            raise ValueError('Stock removal changed base')
        base[key] = dict(ropeUsd=line_price['ropeUsd'],newUsd=fixed/100,withPaidUsd=(fixed+paid)/100,
                         stockChecks=len(variants))
    def option(name,role,pair,weights):
        return dict(name=name,role=role,pairUsd=None if pair is None else pair/100,
                    weights={key:mass(row,upper,lower) for key,row in weights.items()},
                    costs={key:cost(cents(row['newUsd']),pair,paid,goal,stretch,drive)
                           for key,row in base.items()})

    examples = []
    for brake in room['examples']:
        result = option(brake['name'],'service',cents(brake['pairUsd']),brake['weights'])
        for row in brake['costs']:
            ref, = [r for r in tech['rows'] if r['rope']==row['rope'] and r['count']==row['count']]
            derived = result['costs'][row['rope']]
            if (cents(row['newUsd'])-cents(ref['stockUsd'])!=cents(derived['newUsd'])
                    or cents(row['totalUsd'])-cents(ref['stockUsd'])!=cents(derived['withPaidUsd'])):
                raise ValueError('Brake subtotal mismatch')
        for k,w in brake['weights'].items():
            if round(w['partialKg']-worn,6)!=result['weights'][k]['partialKg']:
                raise ValueError('Installed comparison mismatch')
        examples.append(result)
    for key,role in [('serviceExample','service'),('staticExample','holding')]:
        item = brakes['options'][key]
        unit = spec[key]['unitUsd']
        pair = None if unit is None else 2*cents(unit)
        if item['name']!=spec[key]['name'] or item['pairKg']!=2*spec[key]['kg']:
            raise ValueError('Brake scope mismatch')
        examples.append(option(item['name'],role,pair,{'catalogue':item}))
    return dict(sources={p:sha256(data).hexdigest() for p,data in raw.items()},
                checked=room['checked'],otherPricesChecked=joint['checked'],paidUsd=paid/100,
                preferredUsd=goal/100,stretchUsd=stretch/100,base=base,drivePairUsd=drive/100,
                packUsd=joint['packUsd'],limitersUsd=joint['limitersUsd'],carriedM=joint['carriedM'],
                carriedKg=carried,upperKg=upper,lowerKg=lower,trialKg=room['trialKg'],
                examples=examples,customHarnessUsd=None,customHarnessKg=None,completeNewUsd=None,
                completeProjectUsd=None,installedKg=None,verifiedStop=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
