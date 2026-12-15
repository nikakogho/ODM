"""Separate virtual line inventory from active span and lower-segment mass."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from scripts import nine_hip_joint as joint

ROOT, read, require, fit = joint.ROOT, joint.read, joint.require, joint.fit
OUTPUT = 'project/nine-stock.json'
TRIPS = ('nine-row-motion','nine-row-heavy-motion','nine-tall-motion')


def sources():
    pins = joint.sources()
    require(pins==read(joint.OUTPUT)['sources'],'Changed hip control')
    files = [joint.OUTPUT,'scripts/nine_stock.py','scripts/timed_floor.py',
             'scripts/floor_return.py','scripts/entry_length.py','scripts/nine_infer.py',
             'simulation/src/odm_sim/e02_engineering_inputs.py',
             'simulation/src/odm_sim/stage12a2_energy_ports.py']
    files += ['project/'+n+'.json' for n in (*TRIPS,'line-inventory','system-inputs',
              'layout-split','nine-ledger','entry-inputs')]
    for name in files:
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pins.setdefault(name,digest)==digest,'Changed reference '+name)
        if name in ['project/'+n+'.json' for n in TRIPS]:
            for source,value in read(name)['sources'].items():
                require(pins.setdefault(source,value)==value,'Conflicting pin '+source)
    for key,digest in pins.items():
        require(sha256((ROOT/key).read_bytes()).hexdigest()==digest,'Stale input '+key)
    return pins


def change(frame,delta):
    # The original Frame uses a literal 7.01 kg before the frame transfer.
    # Add the signed correction to its moment at that same projected centre.
    require(isfinite(delta) and 7.01+delta>0 and frame.gear+delta>0,'Invalid mass')
    return replace(frame,gear=frame.gear+delta,frame_moment=frame.frame_moment+delta*frame.leg)


def controls():
    inv = read('project/line-inventory.json')['inventory']
    line = read('project/system-inputs.json')['line']
    ledger = read('project/nine-ledger.json')
    split = read('project/layout-split.json')['ledger']
    mass = line['gramsPerMetre']/1000
    require(abs(line['stockFeet']*.3048-inv['stockM'])<1e-9 and
            abs(inv['availableM']*mass-split['lineKg'])<1e-9
            and split['lineKg']==ledger['shared']['line']['kg']
            and abs(split['lineKg']+split['oldHarnessKg']+split['rollersKg']-7.01)<1e-9,
            'Changed lower allocation')
    inputs = read('project/entry-inputs.json')['endpoints']
    cases = []
    for name in TRIPS:
        data = read('project/'+name+'.json')
        shape = data['shape']
        for row in data['rows']:
            if row['case']!='revised':
                continue
            kg = row.get('kg',data.get('kg'))
            cfg = inputs[str(kg)]
            b = row['body']
            frame, = [r for r in ledger['frames'] if r['shape']==shape and r['kg']==kg]
            lower = b['lowerKg']-kg*cfg['person']['lower_fraction']
            upper = b['upperKg']-kg*(1-cfg['person']['lower_fraction'])
            require(cfg['cable']['available_length_each_m']*2==inv['availableM']
                    and abs(lower-7.01-frame['frameKg'])<1e-9
                    and abs(lower+upper-row['gearKg'])<1e-9
                    and abs(b['movingKg']-kg-row['gearKg'])<1e-9,
                    'Inconsistent segment allocation')
            cases.append(dict(kg=kg,shape=shape,dt=row['dt'],lowerGearKg=lower,upperGearKg=upper,
                              frameKg=frame['frameKg'],gearKg=row['gearKg'],stop=row['summary']['stop']))
    require(sorted((r['kg'],r['shape'],r['dt']) for r in cases)==
            [(k,s,d) for k in (60,120) for s in ('short','tall') for d in (.00025,.0005)],
            'Missing motion controls')
    return inv,mass,cases


def report(folder,cache=None):
    pin = sources()
    inv,mass,cases = controls()
    sample,blocked,masks = joint.shapes(folder,cache)
    clear = set(range(128))-blocked-masks['bow']
    prior = [r for r in read(joint.OUTPUT)['rows'] if r['variant']=='bow']
    require(len(sample)==128 and len(clear)==sum(r['geometryClear'] for r in prior),'Changed masks')
    layout = fit.rows.geometry('LBD',10)
    source,_ = fit.rows.stance.templates()
    frames = {p:fit.rows.moved(group,fit.rows.shift(layout,p)) for p,group in source.items()}
    rows = []
    for stock in (inv['availableM'],inv['stockM'],inv['basketM']):
        delta = round((stock-inv['availableM'])*mass,9)
        passed,gear = {},{}
        for pack in fit.PACKS:
            variants = [change(f,delta) for f in frames[pack]]
            gear[pack], = {v.gear for v in variants}
            require(len(variants)==9,'Missing frame')
            passed[pack] = {i for i in clear if fit.joint([
                fit.bounds(f,sample[i]['profile']['stature'],sample[i]['planeMm'])
                for f in variants])==60}
        passed['both'] = passed['nominal'] & passed['allowance']
        if delta==0:
            original = passed['both']
            for j,group in enumerate(('original','next')):
                old, = [r for r in prior if r['group']==group]
                for p,ids in passed.items():
                    require(len(ids & set(range(j*64,j*64+64)))==old['cases'][p]['allClear'],
                            'Lost fixed-setting control')
        rows.append(dict(stockM=stock,lineKg=round(stock*mass,9),deltaKg=delta,gearKg=gear,
                         gained=len(passed['both']-original),lost=len(original-passed['both']),
                         **{k:len(v) for k,v in passed.items()}))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,referenceRuns=cases,rows=rows,drawings=len(sample),geometryClear=len(clear),
                wearerKg=[60,120],kgPerM=mass,physicalFit=None,loadedMotion=None,requiredM=None,
                scope='Virtual lower-segment mass sensitivity. Geometry and upper frame retained. '
                      'The shifted mass shares the pre-frame lower centre. No new motion replay.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder,args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
