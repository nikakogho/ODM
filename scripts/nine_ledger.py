"""Reconcile the revised virtual frame, carried allowances and dated price comparisons."""
import argparse
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

from scripts import nine_expand as motion, small_brake as prices

study,b,require = motion.study,motion.b,motion.require
cents = prices.cents
OUTPUT = 'project/nine-ledger.json'
FILES = ('budget','budget-preferences','basket-limits','price-inputs','packed-layout',
         'layout-split','nine-boxes','nine-spans-replay','nine-expand','joint-inputs',
         'joint-cost','small-brake','harness-room','box-audit-inputs','drive-inputs')


def sources():
    paths = ['project/'+k+'.json' for k in FILES]+['scripts/nine_ledger.py']
    return {k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in paths}


def check_motion(data,rows):
    # Rebuild the engine inputs for every body in the moving comparison.
    # This tests model identity without rerunning or modifying any trajectories.
    original = study.f.p.prior.hold.reference()[:3]
    results = []
    for kg,shape in (*study.PAIRS,study.CONTROL[:2]):
        row, = [x for x in rows if (x['kg'],x['shape'])==(kg,shape)]
        cfg,m,tips,match = study.transfer(kg,shape)
        feet = study.f.p.pitch.floor.shapes()[shape]
        scene = study.r.floor.kernel.experiment(original,cfg,kg,feet)[0].i21.a5b
        d,body = scene.drive,scene.body
        pack,drive = cfg['battery'],cfg['drive']
        require(d.moving_mass_kg==kg+data['nine-expand']['equipmentKg'] and
                abs(body.upper_mass_kg-m.upperMass)<1e-9 and
                isclose(body.lower_mass_kg-kg*cfg['person']['lower_fraction'],row['lowerKg']) and
                isclose(body.upper_mass_kg-kg*(1-cfg['person']['lower_fraction']),row['upperKg']),
                'Segment masses disagree with ledger')
        require(d.gearbox_ratio==drive['gearbox_ratio'] and
                d.motor_kt_n_m_per_a==drive['motor_kt_n_m_per_a'] and
                d.battery_series==pack['series'] and d.battery_parallel==pack['parallel'] and
                d.battery_capacity_a_h==pack['cell_capacity_ah'] and
                2*cfg['cable']['available_length_each_m']==data['joint-cost']['carriedM'],
                'Changed engine inputs')
        results.append(dict(kg=kg,shape=shape,motor=drive['motor_model'],ratio=d.gearbox_ratio,
                            packAh=d.battery_parallel*d.battery_capacity_a_h))
    return results


def frame_rows(data):
    ledger = data['layout-split']['ledger']
    cap = ledger['totalKg']
    lower = ledger['layouts']['prior']
    upperBoxes = data['nine-boxes']['massCases']['catalogue']['boxedAllowanceKg']
    require(cap==30 and lower==ledger['lineKg']+ledger['rollersKg']+ledger['oldHarnessKg']
            and upperBoxes==19.3,'Unexpected split')
    rows = []
    for x in data['nine-spans-replay']['reports']['sameJunction']['results']:
        geo = x['geometry']
        frame = geo['frameKg']
        upper = cap-lower-frame
        require(isclose(upper-upperBoxes,geo['roomKg']),'Unexplained upper remainder')
        rows.append(dict(kg=x['kg'],shape=x['shape'],frameKg=frame,lowerKg=lower+frame,
                         upperKg=upper,unassignedUpperKg=geo['roomKg']))
    require({(r['shape'],r['kg']) for r in rows}==
            {(s,k) for s in ('short','middle','tall') for k in (60,90,120)} and len(rows)==9,
            'Incomplete geometry set')
    return rows


def common_items(data):
    room = data['harness-room']
    gear = room['carriedKg']
    ledger = data['layout-split']['ledger']
    fixed = data['basket-limits']['fixedKg']
    joint = data['joint-cost']
    require(isclose(gear['support'],ledger['frameKg']+ledger['rollersKg']) and
            fixed['controller']+fixed['other']==gear['electronics'] and
            joint['carriedM']*data['drive-inputs']['illustrativeGramsPerM']/1000==gear['line']
            and joint['longStockM']>=joint['carriedM']==room['carriedM'] and
            joint['packUsd']==data['joint-inputs']['pack']['usd'] and
            joint['rows']['regular']['ropeUsd']==data['joint-inputs']['longStock']['regularUsd'],
            'Carried and purchased scopes changed')
    return {
        'power':(gear['power'],joint['packUsd']),
        'controller':(fixed['controller'],None),
        'otherElectronics':(fixed['other'],None),
        'limiterPair':(gear['limiterPair'],room['limitersUsd']),
        'line':(gear['line'],joint['rows']['regular']['ropeUsd']),
        'rollers':(ledger['rollersKg'],None)
    }


def comparisons(data,rows,items):
    room = data['harness-room']
    base = room['examples'][0]
    boxes = data['nine-boxes']['massCases']
    spec = data['box-audit-inputs']
    budget,prefs = data['budget'],data['budget-preferences']
    paid = sum(cents(i['paid']) for i in budget['inventory'])
    require(paid==cents(room['paidUsd'])==cents(budget['paid']) and prefs['includesPastSpending']
            and spec['brake']['name']==base['name']==data['small-brake']['rows'][0]['name'],
            'Scope changed')
    basket = data['basket-limits']
    gear = basket['groups']['gear']
    require(gear['usd']==2*data['price-inputs']['gear']['unitUsd'] and
            room['carriedKg']['drivePair']==2*data['joint-inputs']['actuator']['grams']/1000,
            'Drive comparison changed')
    motors = basket['fixedKg']['motor']
    packed = data['packed-layout']['rows'][0]['items']
    for key,weights in [('motor',[motors]*2),('gear',gear['kg'])]:
        require([sum(i['kg'][j] for i in packed if i['key']==key) for j in (0,1)]==weights,
                'Separate drive allowances changed')
    options = [('replacement',[room['carriedKg']['drivePair']],room['drivePairUsd']),
               ('reuse',[motors+w for w in gear['kg']],gear['usd'])]
    partial = sum(kg for kg,_ in items.values())
    cash = sum(cents(usd) for _,usd in items.values() if usd is not None)
    ledger = data['layout-split']['ledger']
    out = []
    for name,weights,price in options:
        additional = cash+cents(price)+cents(base['pairUsd'])
        subtotal = paid+additional
        if name=='replacement':
            require(subtotal==cents(base['costs']['regular']['withPaidUsd']) and
                    additional==cents(base['costs']['regular']['newUsd']),'Changed price subtotal')
        for source,box in boxes.items():
            pair = box['brakePairKg']
            require(pair==base['weights'][source]['pairKg'],'Changed brake mass')
            headroom = []
            for row in rows:
                for drive in weights:
                    left = ledger['totalKg']-partial-row['frameKg']-pair-drive
                    if name=='replacement':
                        require(isclose(left,ledger['oldHarnessKg']+row['unassignedUpperKg']
                                        +boxes['catalogue']['brakePairKg']-pair)
                                and isclose(left,base['weights'][source]['roomKg']
                                            +ledger['frameKg']-row['frameKg']),
                                'Frame counted twice or old harness included')
                    headroom.append(left)
            limits = [round(op(headroom),6) for op in (min,max)]
            out.append(dict(drive=name,driveKg=weights,driveNewUsd=price,brakeSource=source,
                brakeKg=pair,brakeUsd=base['pairUsd'],combinations=len(headroom),
                beforeHarnessRoomKg=limits,afterReferenceRoomKg=[round(v-ledger['wornKg'],6) for v in limits],
                listedNewUsd=additional/100,withPaidUsd=subtotal/100,
                preferredLeftUsd=(cents(prefs['preferredTotal'])-subtotal)/100,
                stretchLeftUsd=(cents(prefs['stretchTotal'])-subtotal)/100))
    return out


def report():
    pin = sources()
    data = {k:b.read('project/'+k+'.json') for k in FILES}
    old = data['nine-expand']['sources']
    require(old==motion.sources() and data['small-brake']==prices.report(),
            'Recheck inputs against the original studies')
    rows = frame_rows(data)
    items = common_items(data)
    results = comparisons(data,rows,items)
    motion_rows = check_motion(data,rows)
    model = data['box-audit-inputs']['drive']['name']
    pack = data['joint-inputs']['pack']
    require(all(r['motor']=='Flipsky 63100' and r['ratio']==16 and r['packAh']==9
                for r in motion_rows) and model=='RobStride RS04' and pack['wh']/pack['nominalV']==5,
            'Revisit the model mismatch')
    require(pin==sources(),'Inputs changed')
    ledger = data['layout-split']['ledger']
    return dict(sources=pin,frames=rows,engine=motion_rows,boxedDrive=model,
                pricedPackNominalAh=pack['wh']/pack['nominalV'],paidUsd=data['budget']['paid'],
                shared={k:dict(kg=v[0],newUsd=v[1]) for k,v in items.items()},
                harnessAllowanceKg=ledger['oldHarnessKg'],referenceKg=ledger['wornKg'],
                comparisons=results,customHarnessKg=None,customHarnessUsd=None,installedKg=None,
                completeNewUsd=None,completeProjectUsd=None,matchingHardware=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    result = report()
    with parser.parse_args().output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
