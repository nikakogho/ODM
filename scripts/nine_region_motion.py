"""Only replay an admitted paired 10 m storage region at both endpoint masses."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager, nullcontext
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_site_stock as runs, nine_region as region, nine_region_mass as mass

ROOT,read,require = runs.ROOT,runs.read,runs.require
short,tall = runs.short,runs.tall
OUTPUT = 'project/nine-region-motion.json'
MASS = 'project/nine-region-mass.json'
FIELD = 'project/nine-direct-field.json'
RATIOS = {.93:15/45,1.47:30/115}
SHAPES = {'short':60,'tall':120}
STEPS = (.00025,.0005)


def sources():
    pin = runs.sources()
    for path in (FIELD,region.OUTPUT,MASS):
        for name,digest in read(path).get('sources',{}).items():
            require(pin.setdefault(name,digest)==digest,'Conflicting source '+name)
    for name in (FIELD,region.OUTPUT,MASS,'scripts/nine_site_stock.py','scripts/nine_region_motion.py',
                 'scripts/nine_region_mass.py','project/nine-split-budget.json'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pin.setdefault(name,digest)==digest,'Changed source '+name)
    for name,digest in pin.items():
        require(sha256((ROOT/name).read_bytes()).hexdigest()==digest,'Stale '+name)
    return pin


def select(eligible):
    return next((kg for kg in RATIOS if kg in eligible),None)


def gate():
    data = read(MASS)
    field = read(region.OUTPUT)
    require(field==region.report() and field['gridPoses']==7912 and field['neighbors']==6
            and field['unknown'],'Different geometry or boundary criterion')
    require(data['sources']==mass.sources(),'Changed static checks')
    shape,matches,eligible = mass.inputs()
    require((shape,matches,eligible)==(data['region'],data['matches'],data['eligible']),
            'Different paired volume')
    require(shape['cellsPerSide']==len(field['cells']) and shape['perSideL']==field['perSideL'],
            'Different cell counts')
    added = select(eligible)
    stop = None if added is not None else 'No reference pair fits the available volume'
    checks = []
    if added is not None:
        for name in SHAPES:
            for dt in STEPS:
                ref = reference(name,dt,added)
                original = runs.control(name,dt)
                values = ref['static']
                require(ref['rawHash']==original['rawHash'] and values['kg']==SHAPES[name]
                        and abs(ref['gearKg']-original['gearKg']-added)<1e-10
                        and abs(ref['storedKg']+ref['activeKg']-.82)<1e-10,
                        'Different controls')
                checks.append(dict(shape=name,dt=dt,stop=values['stop'],heelMm=values['heelMm']))
                if values['stop']:
                    stop = 'At least one static return failed'
    return dict(accepted=stop is None,stop=stop,checks=checks,enclosureKg=added,
                volumeAvailableL=2*shape['perSideL'],cellsPerSide=shape['cellsPerSide'])


def reference(shape,dt,added):
    ref, = [r for r in read(MASS)['rows']
            if (r['kg'],r['dt'],r['addedKg'])==(SHAPES[shape],dt,added)]
    return ref


def capacity(bounds,added,litres):
    lo,hi = bounds
    require(0<lo<=hi<=5,'Invalid actual deployment')
    stored = 10-2*lo
    required = stored*RATIOS[added]
    return dict(storedPairM=stored,volumeNeededL=required,volumeAvailableL=litres,
                observedWithin=required<=litres,roomL=litres-required)


@contextmanager
def configuration(shape,dt,*,added):
    kg = SHAPES[shape]
    source = short if shape=='short' else tall
    # #628 starts with the original fully carried 10 m setup. It must
    # run before the adapters below replace the old geometry lookup.
    with (tall.static.profile(kg) if shape=='tall' else nullcontext()):
        prepared = mass.shifted('revised',kg,dt,added)
    cfg,m,tips = prepared
    ref = reference(shape,dt,added)
    original = runs.control(shape,dt)
    require(m.kg==kg and abs(m.gearKg-original['gearKg']-added)<1e-10 and
            abs(m.gearKg-ref['gearKg'])<1e-10 and cfg['cable']['available_length_each_m']==5.,
            'Incorrect mass or inventory')
    lower = kg+m.gearKg-m.upperMass
    require(abs(lower-ref['lowerKg'])<1e-10 and
            abs(lower*cfg['body']['lower_radius_gyration_m'][0]**2-ref['pitchKgM2'])<1e-10,
            'Different lower body')
    def frozen(case):
        require(case=='revised','Unexpected control layout')
        return deepcopy(prepared)
    old = short.model.row
    def check(case):
        result = old(case)
        for key in ('gearKg','lowerKg','upperKg','heelMm','matchM','referenceM','stop'):
            require(result[key]==ref['static'][key],'Static control mismatch '+key)
        return result
    with patch.object(source,'lighter',frozen),patch.multiple(short.model,KG=kg,model=frozen,row=check):
        yield source


def simulate(job):
    root,shape,dt,added = job
    # Reuse the recording mechanism only. Replace #621's off-wearer
    # assumption in full before the static check and before any integration.
    with patch.object(runs,'change',partial(configuration,added=added)):
        runs.simulate((root,shape,dt))


def generate(path):
    pin = sources()
    check = gate()
    require(check['accepted'],'No verified shared configuration')
    path.mkdir(parents=True)
    jobs = [(path,s,dt,check['enclosureKg']) for dt in STEPS for s in SHAPES]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(simulate,jobs,timeout=1200))
    require(pin==sources(),'Changed sources')
    (path/'identity.json').write_text(json.dumps(pin),encoding='utf8')


def summarize(root,shape,dt,check):
    path = root/shape/str(round(dt*1e6))
    added = check['enclosureKg']
    ref = reference(shape,dt,added)
    static = read(path/'static.json')
    require(static==ref['static'],'Changed static preflight')
    frozen = {k:v for k,v in ref.items() if k!='static'}
    control = runs.control(shape,dt)
    if shape=='short':
        old = control['landing']
    else:
        old, = [r for r in read(runs.light.OUTPUT)['rows'] if r['dt']==dt]
    require(control['rawHash']==old['rawHash'],'Different motion history')
    result = dict(shape=shape,kg=SHAPES[shape],dt=dt,controlHash=control['rawHash'],
                  controlMetrics=runs.metrics(old),static=static,trial=None,trialMetrics=None,
                  frozen=frozen,enclosureKg=added,availableEachM=5.)
    if static['stop']:
        return result
    with configuration(shape,dt,added=added):
        trial = runs.movement(path,shape,dt,static)
    b = trial['body']
    for key in ('totalKg','movingKg','lowerKg'):
        require(abs(b[key]-control['body'][key]-added)<1e-9,'Mass mismatch')
    for key in ('upperKg','upperCentre','upperInertia','ratio','capacityAh'):
        np.testing.assert_allclose(b[key],control['body'][key],rtol=0,atol=1e-10)
    require(abs(b['lowerInertia'][0]-ref['pitchKgM2'])<1e-10,'Different pitch inertia')
    model, = [r['model'] for r in read('project/posture-path.json')['cases']
              if (r['kg'],r['profile'])==(SHAPES[shape],shape)]
    projected = mass.old.prior.projected(b['lowerCentre'],model['flat'])
    np.testing.assert_allclose(projected,ref['lowerMm'],rtol=0,atol=1e-9)
    result['trial'] = trial
    result['capacityThroughS'] = trial['summary']['endS']
    result.update(capacity(read(path/'bounds.json'),added,check['volumeAvailableL']))
    if trial.get('landing'):
        result['trialMetrics'] = runs.metrics(trial['landing'])
    return result


def report(path):
    pin = sources()
    check = gate()
    rows = []
    if check['accepted']:
        require(path and read(path/'identity.json')==pin,'Missing or changed replay')
        rows = [summarize(path,s,dt,check) for s in SHAPES for dt in STEPS]
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,gate=check,rows=rows,rangeValidated=None,physicalFit=None,
                requiredReserveM=None,peakConverged=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    elif args.output:
        result = report(args.folder)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or --output')
