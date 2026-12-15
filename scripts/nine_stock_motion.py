"""Transfer the virtual lower inventory change to the strict tall return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_tall_motion as previous

cases = previous.cases
static,study = cases.static,cases.study
model = static.model
ROOT,read,require = previous.ROOT,previous.read,previous.require
KG,DELTA = 120,3.28
OUTPUT = 'project/nine-stock-motion.json'
BASE = model.model


def lighter(case):
    cfg,m,tips = BASE(case)
    ref, = [r['model'] for r in read(study.cases.d.p.OUTPUT)['cases']
            if r['kg']==KG and r['profile']=='tall']
    old = KG+m.gearKg-m.upperMass
    new = old-DELTA
    # The inventory allowance was assigned before the rigid frame transfer.
    # In coordinates of the current lower COM its original centre is -delta.
    delta = np.array([0.,*ref['lower']])-np.array([0.,*m.lower])
    shift = DELTA*delta/new
    def diag(v):
        return v@v-v*v
    def move(v):
        return tuple(map(float,np.array(v)-shift[-len(v):]))
    bd,gear,geometry = (cfg[k] for k in ('body','equipment','geometry'))
    # Remove a point mass about the old COM and re-centre the remainder.
    inertia = old*np.square(bd['lower_radius_gyration_m'])-DELTA*diag(delta)-new*diag(shift)
    require(np.all(inertia>0),'Invalid lower inertia')
    m = replace(m,gearKg=m.gearKg-DELTA,lower=move(m.lower),eye=move(m.eye),
                tips=tuple(map(move,m.tips)))
    gear.update(mass_kg=m.gearKg,lower_fraction=(gear['lower_fraction']*gear['mass_kg']-DELTA)/m.gearKg)
    bd.update(lower_com_to_joint_local_m=[0.,*m.lower],lower_radius_gyration_m=np.sqrt(inertia/new).tolist())
    for side in ('left','right'):
        key = side+'_eye_lower_local_m'
        geometry[key] = list(move(geometry[key]))
    require(cfg['cable']['available_length_each_m']==25.,'Changed baseline inventory')
    cfg['cable']['available_length_each_m'] = 5.
    return cfg,m,tuple(map(move,tips))


def simulate(args):
    path,dt,ref = args
    advance = study.r.floor.advance
    extrema = [float('inf'),0.]
    def capture(ctx,m,q,v,paid,*args):
        require(0<paid<=5.,'Virtual inventory exceeded')
        extrema[0],extrema[1] = min(extrema[0],paid),max(extrema[1],paid)
        return advance(ctx,m,q,v,paid,*args)
    with patch.object(model,'model',lighter),patch.object(study.r.floor,'advance',capture):
        cases.run((path,KG,dt,ref))
    return extrema


def generate(path):
    path.mkdir(parents=True)
    control = static.row((KG,'revised'))
    ref, = [r for r in read(static.OUTPUT)['rows'] if r['kg']==KG and r['case']=='revised']
    require(json.loads(json.dumps(control))==ref,'Different static control')
    with patch.object(model,'model',lighter):
        trial = static.row((KG,'revised'))
    (path/'static.json').write_text(json.dumps(trial,allow_nan=False),encoding='utf8')
    if not trial['stop']:
        folder = path/str(KG)
        folder.mkdir()
        with ProcessPoolExecutor(max_workers=2) as pool:
            bounds = list(pool.map(simulate,[(folder,dt,trial) for dt in sorted(cases.STEPS)],timeout=1200))
        (path/'bounds.json').write_text(json.dumps(bounds,allow_nan=False),encoding='utf8')


def sources():
    pins = previous.sources()
    require(pins==read(previous.OUTPUT)['sources'],'Original motion sources changed')
    for name in (previous.OUTPUT,static.OUTPUT,'project/system-inputs.json','project/nine-stock-moments.json',
                 'project/nine-return-matrix.json','scripts/nine_stock_motion.py'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pins.setdefault(name,digest)==digest,'Changed source '+name)
    return pins


@contextmanager
def analysis(ref):
    # The original cache is keyed only by wearer mass. Keep the two
    # inventories separate while reconstructing both projected endpoints.
    def lookup(path):
        return dict(rows=[ref]) if path==static.OUTPUT else read(path)
    def clear():
        previous.setup.cache_clear()
        previous.static_position.cache_clear()
    clear()
    try:
        with patch.object(model,'model',lighter), patch.object(previous,'read',lookup):
            yield
    finally:
        clear()


def controls(folder):
    ref, = [r for r in read(static.OUTPUT)['rows'] if r['kg']==KG and r['case']=='revised']
    original = [r for r in read(previous.OUTPUT)['rows'] if r['kg']==KG]
    strict = [r for r in read('project/nine-return-matrix.json')['rows']
              if r['shape']=='tall' and r['kg']==KG and not r['diagnostic']]
    require(len(strict)==len(original)==2,'Incomplete control grid')
    for row in original:
        repeated = previous.row(folder,ref,row['dt'])
        require(json.loads(json.dumps(repeated))==row,'Changed original replay summary')
        matrix, = [x for x in strict if x['stepMs']==row['dt']*1000]
        require(matrix['endS']==row['summary']['endS']==22 and
                matrix['freeMs']==row['summary']['freeMs'] and
                row['summary']['stop']=='No unique final equilibrium','Wrong control')
    return original


def report(path,control):
    pin = sources()
    require(abs((50-10)*read('project/system-inputs.json')['line']['gramsPerMetre']/1000-DELTA)
            <1e-12,'Different inventory mass')
    original = controls(control)
    ref = read(path/'static.json')
    rows = []
    if not ref['stop']:
        with analysis(ref):
            for dt,bounds in zip(sorted(cases.STEPS),read(path/'bounds.json'),strict=True):
                row = previous.row(path,ref,dt)
                prior, = [r for r in original if r['dt']==dt]
                old,new = prior['body'],row['body']
                require(all(abs(old[k]-new[k]-DELTA)<1e-9 for k in ('movingKg','totalKg','lowerKg')),
                        'Incorrect inventory allocation')
                for key in ('upperKg','upperInertia','upperCentre'):
                    np.testing.assert_allclose(old[key],new[key],rtol=0,atol=1e-10)
                expected, = [x['lighter'] for x in read('project/nine-stock-moments.json')['rows']
                             if x['rawHash']==prior['rawHash']]
                for key in ('lowerKg','upperKg','totalKg','lowerCentre','upperCentre',
                            'lowerInertia','upperInertia'):
                    np.testing.assert_allclose(expected[key],new[key],rtol=0,atol=1e-10)
                require(abs(ref['heelMm']-expected['heelMm'])<1e-8,'Different static margin')
                raw = read(cases.filename(path/str(KG),'revised',dt))
                trip = raw['result']['trip']
                require(0<bounds[0]<=bounds[1]<=5,'Inventory range')
                for phase in (raw['ascent'],trip):
                    if phase:
                        for x in phase['trace']:
                            paid = (ref['start']['paidMm']-x['actualMm'])/1000
                            require(bounds[0]-1e-10<=paid<=bounds[1]+1e-10,'Lost inventory extrema')
                pause = trip['pause'] if trip else None
                if row['summary']['stage']=='complete':
                    require(pause['count']==round(1/dt)+1 and row['summary']['endS']==24,
                            'Incomplete final hold')
                row.update(paidRangeM=bounds,availableEachM=5.,pause=pause)
                rows.append(row)
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,savedKg=DELTA,control=original,static=ref,rows=rows,
                rangeValidated=None,physicalFit=None,requiredReserveM=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--control',type=Path,default=ROOT/'tmp/tall-533')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    elif args.folder and args.output:
        result = report(args.folder,args.control)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or both --folder and --output')
