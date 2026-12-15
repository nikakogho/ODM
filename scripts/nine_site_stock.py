"""Paired virtual mass sensitivity with unused inventory supported off wearer."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_short_stock as short, nine_light_landing as light, nine_stock_moments as moments

ROOT,read,require = short.ROOT,short.read,short.require
tall,landing = short.stock,short.landing
OUTPUT = 'project/nine-site-stock.json'
DENSITY = .082


def control(shape,dt):
    source = short if shape=='short' else tall
    row, = [r for r in read(source.OUTPUT)['rows'] if r['dt']==dt]
    require(row['kg']==source.KG and row['availableEachM']==5. and not row['summary']['stop'],
            'Different original trajectory')
    return row


@contextmanager
def change(shape,dt):
    # Both adapters start from the 50 m comparison. Keep the complete
    # 10 m allowance available in the virtual cable model.
    source = short if shape=='short' else tall
    keep = 2*control(shape,dt)['paidRangeM'][1]
    with patch.object(source,'DELTA',(50-keep)*DENSITY), \
         patch.multiple(short.model,KG=source.KG,model=source.lighter):
        yield source


def simulate(job):
    root,shape,dt = job
    with change(shape,dt) as source:
        kg = source.KG
        path = root/shape/str(round(dt*1e6))
        path.mkdir(parents=True)
        if shape=='short':
            ref = dict(short.model.row('revised'),kg=kg)
        else:
            ref = tall.static.row((kg,'revised'))
        (path/'static.json').write_text(json.dumps(ref,allow_nan=False),encoding='utf8')
        print(shape,dt,ref['gearKg'],ref['stop'],flush=True)
        if ref['stop']:
            return
        folder = path/str(kg)
        folder.mkdir()
        if shape=='short':
            cfg,m,tips = short.lighter('revised')
            setup = cfg,m,tips,short.model.states(cfg,m)[-1]
            target = short.cases.experiment.targets(setup)[short.cases.K]
            require(target['referenceM']==ref['referenceM'],'Different reference')
            bounds = short.record((folder,dt,setup,target))
        else:
            floor = tall.study.r.floor
            advance = floor.advance
            tick = -round(12/dt)-1
            rows = []
            def capture(ctx,m,q,v,paid,speed,step,mu):
                nonlocal tick
                out,r = advance(ctx,m,q,v,paid,speed,step,mu)
                require(step==dt,'Changed time grid')
                if tick>=round(12/dt):
                    rows.append([tick,r['mode'],r['floor'],r['rear'],r['front'],r['wall'],
                                 r['gap']*1000,r['work'],r['pull'],r['com'],v[0],paid])
                tick += 1
                return out,r
            with patch.object(floor,'advance',capture):
                bounds = tall.simulate((folder,dt,ref))
            with (folder/f'floor-{round(1e6*dt)}.json').open('x',encoding='utf8') as out:
                json.dump(rows,out,allow_nan=False,separators=(',',':'))
        (path/'bounds.json').write_text(json.dumps(bounds,allow_nan=False),encoding='utf8')


def generate(path):
    path.mkdir(parents=True)
    jobs = [(path,s,dt) for dt in sorted(short.cases.STEPS) for s in ('short','tall')]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(simulate,jobs,timeout=1200))


def sources():
    pin = {}
    for module in (short,tall,light):
        old = read(module.OUTPUT)['sources']
        require(old==module.sources(),'Changed control '+module.OUTPUT)
        for name,digest in old.items():
            require(pin.setdefault(name,digest)==digest,'Conflicting pin '+name)
    for name in (short.OUTPUT,tall.OUTPUT,light.OUTPUT,'project/system-inputs.json',
                 'scripts/nine_stock_moments.py','scripts/nine_site_stock.py'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pin.setdefault(name,digest)==digest,'Changed input '+name)
    return pin


def verify_body(shape,ref,result,removed):
    pre, = [r['model']['lower'] for r in read(short.cases.study.cases.d.p.OUTPUT)['cases']
            if r['kg']==ref['kg'] and r['profile']==shape]
    # Independent additivity check from the 10 m moving body rather than
    # the 50 m source used by the static and motion generators.
    old,new = ref['body'],result['body']
    mass,centre,inertia = moments.subtract(old,np.array([0.,*pre]),removed)
    for key,value in (('lowerKg',mass),('lowerCentre',centre),('lowerInertia',inertia),
                      ('totalKg',old['totalKg']-removed),('movingKg',old['movingKg']-removed)):
        moments.check(new[key],value)
    for key in ('upperKg','upperCentre','upperInertia','ratio','capacityAh'):
        moments.check(new[key],old[key])


def movement(path,shape,dt,ref):
    bounds = read(path/'bounds.json')
    require(0<bounds[0]<=bounds[1]<=5,'Inventory range')
    if shape=='short':
        cfg,m,tips = short.lighter('revised')
        setup = cfg,m,tips,short.model.states(cfg,m)[-1]
        target = short.cases.experiment.targets(setup)[short.cases.K]
        require((target['matchM'],target['referenceM'])==(ref['matchM'],ref['referenceM']),
                'Changed short reference')
        return short.summarize(path,ref,dt,bounds,target)
    with tall.analysis(ref):
        result = tall.previous.row(path,ref,dt)
    original = read(tall.cases.filename(path/str(tall.KG),'revised',dt))
    trip = original['result']['trip']
    result.update(shape=shape,paidRangeM=bounds,availableEachM=5.,
                  pause=trip['pause'] if trip else None,landing=None)
    if result['summary']['stage']=='complete':
        result['landing'] = landing.summarize(path,result)
    return result


def metrics(obs):
    return dict(freeMs=obs['summary']['freeMs'],floorGaps=obs['gaps'],
                impulse250Ns=next(w['impulseNs'] for w in obs['windows'] if w['ms']==250),
                wallGaps=obs['wallGaps'],transferWallMinN=obs['support'][0]['minWallN'],
                transferZeroMs=obs['support'][0]['zeroWallMs'],holdWallMinN=obs['pause']['minWallN'],
                holdFloorMinPercent=obs['summary']['lowPercent'])


def summarize(root,shape,dt):
    path = root/shape/str(round(dt*1e6))
    ref = control(shape,dt)
    if shape=='short':
        old = ref['landing']
    else:
        old, = [r for r in read(light.OUTPUT)['rows'] if r['dt']==dt]
    require(old['rawHash']==ref['rawHash'] and old['summary']==ref['summary'],'Unmatched landing')
    static = read(path/'static.json')
    frozen = 2*ref['paidRangeM'][1]*DENSITY
    removed = 10*DENSITY-frozen
    require(abs(static['gearKg']-ref['gearKg']+removed)<1e-10,'Incorrect mass adjustment')
    record = dict(shape=shape,kg=ref['kg'],dt=dt,controlHash=ref['rawHash'],controlGearKg=ref['gearKg'],
                  controlPaidRangeM=ref['paidRangeM'],controlMetrics=metrics(old),availableEachM=5.,
                  frozenKg=frozen,offWearerKg=removed,static=static,trial=None,trialMetrics=None,
                  actualMaxKg=None,actualMinusFrozenKg=None)
    if static['stop']:
        return record
    with change(shape,dt):
        result = movement(path,shape,dt,static)
    verify_body(shape,ref,result,removed)
    bounds = read(path/'bounds.json')
    peak = 2*bounds[1]*DENSITY
    if result['landing'] is not None:
        record['trialMetrics'] = metrics(result['landing'])
    return dict(record,trial=result,actualMaxKg=peak,actualMinusFrozenKg=peak-frozen)


def report(root):
    pin = sources()
    require(read('project/system-inputs.json')['line']['gramsPerMetre']==DENSITY*1000,'Changed density')
    rows = [summarize(root,s,dt) for s in ('short','tall') for dt in sorted(short.cases.STEPS)]
    require(len(rows)==4 and pin==sources(),'Missing pair or changed sources')
    return dict(sources=pin,rows=rows,gramsPerM=1000*DENSITY,inventoryM=10,priceChangeUsd=0,
                physicalFit=None,rangeValidated=None,requiredReserveM=None,siteCostUsd=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    elif args.folder and args.output:
        result = report(args.folder)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or both --folder and --output')
