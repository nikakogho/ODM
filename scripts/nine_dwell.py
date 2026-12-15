"""Hold the virtual command fixed at the reading point to check for late contact."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_weighted_cases as cases, nine_weighted as prior

study, require, b = cases.study, cases.require, cases.b
OUTPUT = 'project/nine-dwell.json'


def sources():
    pin = prior.sources()
    require(pin==b.read(prior.OUTPUT)['sources'], 'Changed weighted comparison')
    return {**pin, **{key:sha256((b.ROOT/key).read_bytes()).hexdigest()
                     for key in (prior.OUTPUT, 'scripts/nine_dwell.py')}}


def dwell(args):
    folder, case, dt, setup = args
    cfg, m, _, match = setup
    label = (60,'short',dt,1.9)
    original = cases.kernel.experiment
    bodies = []
    def checked(*args):
        ctx = original(*args)
        bodies.append(cases.inspect(ctx,cfg,m))
        return ctx
    def wait(t, reference, unused):
        return reference, 0.
    # The original schedule accesses estimateMm before calling finish. Return
    # a placeholder to that interface only. No final transfer is requested.
    def no_target(method,model,config,obs):
        require(model==m and method=='hold','Wrong model')
        obs['estimateMm'] = match*1000
    saved, digest = prior.read(folder,case,'pitch',label,setup)
    ref, = [x for x in b.read(prior.OUTPUT)['rows'] if x['case']==case and x['dt']==dt]
    require(digest==ref['pitch']['rawHash'], 'Changed ascent')
    def archived(job):
        require(tuple(job)==label[:3], 'Unexpected request')
        return saved['ascent']
    replay = study.r.run
    def capture(job):
        result = replay(job)
        if 'firstTouch' not in result:
            require(result['stop'].startswith('Floor solve returned'), 'Unexpected stop')
            # The archived early exit omits firstTouch. Recover it from mode changes.
            first = next(e for e in result['events'] if e['s']>=12 and e['mode']!='free')
            result['firstTouch'] = dict(s=first['s'])
        return result
    with patch.object(study.r.climb,'run',archived), patch.object(study.r,'run',capture), \
         patch.object(cases.kernel,'experiment',checked), patch.object(study,'target',no_target), \
         patch.object(study.f.old.study,'finish',wait):
        data = study.experiment(label,'hold',setup)
    trip = data['trip']
    require(trip and trip['prefixChecked']==481 and len(bodies)==1 and json.loads(json.dumps(bodies[0]))==saved['body']
            and trip['end']>=22 and (trip['end']==24 or trip['stop']) and trip['firstTouch'], 'Incomplete hold')
    obs = data['observed']
    del obs['estimateMm']
    from scripts import nine_expand as compare
    gaps = compare.recovery.s.ref.gaps(trip['events'], trip['firstTouch']['s'], dt, trip['end'])
    changes = [e for e in trip['events'] if e['s']>=22]
    return dict(case=case,dt=dt,gearKg=m.gearKg,body=bodies[0],matchM=match,
                ascentHash=compare.recovery.digest(data['ascent']['trace']),
                traceHash=compare.recovery.digest(trip['trace']),reading=obs,
                landing=trip['observation'],firstS=trip['firstTouch']['s'],gaps=gaps,
                stop=trip['stop'],endS=trip['end'],events=changes,
                final=trip['trace'][-1] if not trip['stop'] else None,pause=trip['pause'],
                samples=[r for r in trip['trace'] if r['s']>=22])


def report(folder):
    pin = sources()
    jobs = []
    for case in cases.CASES:
        setup = cases.prepare(case)
        jobs.extend((folder,case,dt,setup) for dt in study.STEPS)
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(dwell,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,finalTransfer=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--folder', required=True, type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(data,fp,indent=2,allow_nan=False)
        fp.write('\n')
