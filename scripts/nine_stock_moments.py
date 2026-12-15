"""Reconcile the ten archived bodies and a lighter fixed-inventory control."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import cos, hypot, sin
from pathlib import Path

import numpy as np

from scripts import nine_inventory_runs as runs, nine_sweep_balance as sweep

chest, fit = sweep.chest, sweep.fit
stock = chest.prior.stock
ROOT, read, require = runs.ROOT, runs.read, runs.require
OUTPUT = 'project/nine-stock-moments.json'
TRADE = 'project/nine-stock-trade.json'
SPAN = 'project/nine-inventory-span.json'


def sources():
    pin = sweep.sources()
    require(pin==read(sweep.OUTPUT)['sources'] and runs.sources()==read(runs.OUTPUT)['sources'],
            'Changed source controls')
    for name in (runs.OUTPUT,TRADE,SPAN):
        for k,v in read(name)['sources'].items():
            require(pin.setdefault(k,v)==v,'Conflicting source '+k)
    for name in (runs.OUTPUT,sweep.OUTPUT,TRADE,SPAN,'scripts/nine_stock_moments.py'):
        pin[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    for k,v in pin.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Stale source '+k)
    return pin


def check(a,b):
    np.testing.assert_allclose(a,b,atol=1e-9,rtol=0)


def subtract(body,pre,removed):
    # Both vectors point from the corresponding centre towards the joint.
    old = np.array(body['lowerCentre'])
    mass = body['lowerKg']-removed
    require(0<=removed<=4.1 and mass>0,'Invalid removal')
    new = old+(old-pre)*removed/mass
    def point(d):
        return d@d-d*d
    inertia = body['lowerInertia']-removed*point(old-pre)-mass*point(new-old)
    require(min(inertia)>0,'Nonpositive inertia')
    check(mass*new+removed*pre,body['lowerKg']*old)
    return mass,new,inertia


def field(f,kg,h,plane,inventory,box):
    # Outer bound for any fraction of this inventory on the torso. Vary
    # height and depth moments independently, including zero for each.
    base = chest.solve(f,kg,h,plane,0,0,0)
    total = kg+f.gear
    K = f.spring/f.gravity
    require(f.leg<0 and min(box['yRangeMm']+box['zRangeMm'])>0,'Check moment signs')
    low = base['lowerKgM']
    high = low-inventory*f.leg
    front = 55*h/640-1000*(high+K*f.limit)/total
    H = low+total*(.025*h/640-fit.EPS_MM/1000)
    a = f.angle-H/K
    margins = []
    for y,z in product((0,max(box['yRangeMm'])),(0,max(box['zRangeMm']))):
        Y,Z = base['yKgM']+inventory*y/1000,base['zKgM']+inventory*z/1000
        require(hypot(Y,Z)<K,'Check pitch uniqueness')
        for s in (-1,1):
            q = f.angle+s*f.limit
            require(s*(Y*sin(q)+Z*cos(q))<K*f.limit,'Check pitch bracket')
        margins.append(Y*sin(a)+Z*cos(a)+H)
    bound = 500*min(margins)/total if min(margins)>0 else None
    return dict(heelBoundMm=bound,frontBoundMm=front,clear=bound is not None and front>0)


def stance(f,kg,h,plane,b,pre,removed):
    mass,centre,inertia = subtract(b,pre,removed)
    adjusted = stock.change(f,-removed)
    result = chest.solve(adjusted,kg,h,plane,0,0,0)
    upper = b['upperKg']
    check([mass,upper],[result['lowerKg'],result['upperKg']])
    check(upper*np.array(b['upperCentre'][1:]),[result['yKgM'],result['zKgM']])
    check(-mass*(centre[1]*sin(f.angle)+centre[2]*cos(f.angle)),result['lowerKgM'])
    return dict(gearKg=adjusted.gear,totalKg=mass+upper,lowerCentre=centre.tolist(),
                lowerInertia=inertia.tolist(),upperCentre=b['upperCentre'],
                upperInertia=b['upperInertia'],**result)


def report():
    pin = sources()
    prior = read(runs.OUTPUT)
    inventory = {r['carriedM']:r['lineKg'] for r in read(TRADE)['rows']}
    removed = round(inventory[50]-inventory[10],8)
    require(removed==3.28 and inventory[10]==.82,'Changed inventory')
    span = read(SPAN)
    check(span['activeMaxM'],prior['sampledPairMaxM'])
    frames = fit.rows.stance.templates()[0]['nominal']
    moved = fit.rows.moved(frames,fit.rows.shift(fit.rows.geometry('LBD',10),'nominal'))
    refs = read(chest.OUTPUT)['rows']
    models = read('project/posture-path.json')['cases']
    rows = []
    for run in prior['rows']:
        shape,kg = run['shape'],run['kg']
        _,name = runs.GRID[shape,kg]
        r, = [r for r in read('project/nine-'+name+'.json')['rows']
              if r['rawHash']==run['rawHash']]
        ref, = [v for v in refs if (v['shape'],v['kg'],v['pack'])==(shape,kg,'nominal')]
        f, = [v for v,t in zip(moved,ref['frames'],strict=True)
              if (t['frameShape'],t['frameKg'])==(shape,kg)]
        model, = [v['model'] for v in models if (v['profile'],v['model']['kg'])==(shape,kg)]
        pre = np.array([0.,*model['lower']])
        h,plane,b = ref['statureMm'],ref['planeMm'],r['body']
        require((r['case'],r['order'],r['stepMm'],r['planeMm'],1000*r['dt'])==
                ('revised','LBD',10,plane,run['stepMs']) and b['ratio']==16 and b['capacityAh']==9
                and run['stop']==r['summary']['stop'] and run['endS']==r['summary']['endS'],
                'Unmatched archive')
        check([model['flat'],f.leg],[f.angle,-pre[1]*sin(f.angle)-pre[2]*cos(f.angle)])
        original,lighter = [stance(f,kg,h,plane,b,pre,d) for d in (0,removed)]
        check([b['movingKg'],b['totalKg'],run['gearKg']],[kg+f.gear,kg+f.gear,f.gear])
        check(original['heelMm'],f.margin(kg,h,plane))
        box, = [t for t in read(sweep.OUTPUT)['rows'] if
                (t['shape'],t['frameShape'],t['frameKg'],t['pack'])==(shape,shape,kg,'nominal')]
        bounds = field(stock.change(f,-removed),kg,h,plane,inventory[10],box)
        rows.append(dict(shape=shape,kg=kg,stepMs=run['stepMs'],rawHash=run['rawHash'],
                         stop=run['stop'],endS=run['endS'],boundedThroughS=run['boundedThroughS'],
                         original=original,lighter=lighter,torsoBounds=bounds))
    require(len(rows)==10 and pin==sources(),'Changed comparison')
    static = read('project/nine-row-frame.json')
    return dict(sources=pin,rows=rows,removedKg=removed,pairKg=static['pairKg'],packKg=static['packKg'],
                loadedMotion=None,physicalFit=None,requiredInventoryM=None,
                scope='Recorded body inputs and zero-pull stance. No lighter runs or changed '
                      'prices. Stops describe only the original records. Torso bounds are separate.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
