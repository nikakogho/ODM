"""Check calibrated holds, fresh ascent prefixes and last-second virtual support."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_expand_cases as study

f,b,r,require = study.f,study.b,study.r,study.require
recovery = study.prev.recovery
reference = study.prev.cases.ref
OUTPUT = 'project/nine-expand.json'


def sources():
    k = 'scripts/nine_expand.py'
    return {**study.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def calibration(pair):
    kg,name = pair
    h = f.h
    cfg,m,tips,match = study.transfer(kg,name)
    def layout(case,branch,config):
        require(case[0]==name and case[1].kg==kg and branch==1.9 and
                config['person']==cfg['person'],'Unexpected hold')
        config.update(cfg)
        return m,tips
    with patch.object(h,'layout',layout):
        row = h.evaluate((name,kg,1.9,h.STEP))
    dx = f.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]
    dx -= cfg['geometry']['left_eye_lower_local_m'][0]
    state = list(r.drive.slip.solve(m,.3,200))[-1]
    length,pull,_ = r.drive.prior.equal.line.measure(m,state,1.,cfg['cable'],dx)
    require(row['passed'] and length==match and
            max(abs(x-match) for x in row['initial']['paidM'])<1e-9 and
            max(abs(x-pull) for x in row['initial']['tensionN'])<1e-6,'Reference disagrees')
    return dict(hold=row,matchM=match,pullN=pull)


def read(folder,method,job):
    path = f.filename(folder/method,job)
    data = b.read(path)
    kg,name,dt,_ = job
    profile = 'revised-middle' if name=='middle' else name
    require(data['job']==list(job) and data['method']==method,'Wrong run')
    for run in (data['ascent'],data['trip']):
        if run:
            require((run['kg'],run['profile'],run['dt'],run['gearKg'],run['mu'])==
                    (kg,profile,dt,30,.3),'Wrong inputs')
    return data,sha256(path.read_bytes()).hexdigest()


def control(folder):
    job = study.CONTROL
    data,key = read(folder,'pitch',job)
    old, = [x for x in b.read(reference.OUTPUT)['rows'] if x['dt']==job[2]]
    motion = old['results']['pitch']['motion']
    trip = data['trip']
    require(trip['prefixChecked']==481 and trip['stop'] is None and
            recovery.digest(trip['trace'])==motion['traceHash'] and
            trip['pause']==motion['load']['pause'],'Control did not reproduce')
    return dict(job=job,traceHash=motion['traceHash'],rawHash=key)


def describe(data,other,job,cfg,m):
    up,trip,obs = data['ascent'],data['trip'],data['observed']
    require(up==other['ascent'],'Different ascent')
    if up['stop']:
        require(trip is None and not obs,'Unexpected return')
        return dict(stage='ascent',stop=up['stop'],endS=up['end'],load=None,last=up['trace'][-1])
    require(up['end']==12 and len(up['trace'])==481,'Incomplete ascent')
    if not obs:
        require(trip and trip['stop'] and trip['end']<=22 and
                dict(trip,method=None)==dict(other['trip'],method=None),'Different early stop')
        return dict(stage='before reading',stop=trip['stop'],endS=trip['end'],load=None,
                    last=trip['trace'][-1],traceHash=recovery.digest(trip['trace']))
    keys = ('paidMm','pullN','loadN','location','pivot','mode','roots')
    require(all(obs.get(k)==other['observed'].get(k) for k in keys),'Different reading')
    if 'roots' in obs:
        reading = {k:obs[k] for k in keys[:3]}
        fine = study.inv.estimate(m,cfg,reading,.005)['pitch']
        reference.survey.check_resolution(obs['roots'],fine)
    if 'noEstimate' in data:
        require(trip is None and 'estimateMm' not in obs,'Unexpected target')
        return dict(stage='reading',stop=data['noEstimate'],endS=22,load=None,observation=obs)
    if data['method']=='pitch':
        pred, = study.inv.feasible(obs['roots'])
        require(pred['wallN']>0 and obs['usedM']==pred['positionM'],'Wrong prediction')
    else:
        require(obs['usedM']==obs['location'],'Wrong comparison')
    fine = study.s.select(study.s.solve(m,cfg,obs['usedM'],.005))
    require(abs(fine['paidMm']-obs['estimateMm'])<1e-7,'Changed target')
    motion = recovery.summary(data,other if other['trip'] else data,job)
    landing = trip['observation']
    if other['trip']:
        require(all(landing[k]==other['trip']['observation'][k] for k in
                    ('first','windowS','impulseNs','peakN','windowFloorWorkJ')),'Changed contact')
    return dict(motion,stage='after reading',observation=obs,landing=landing,
                positionErrorMm=(obs['usedM']-obs['location'])*1000)


def compare(folder,pair,dt,setup):
    kg,name = pair
    job = kg,name,dt,1.9
    pitch,key = read(folder,'pitch',job)
    exact,base = read(folder,'exact',job)
    cfg,m = setup[:2]
    obs = pitch['observed']
    sensitivity = (reference.perturb(dict(obs,locationM=obs['location']),cfg,m)
                   if 'roots' in obs else None)
    return dict(kg=kg,shape=name,dt=dt,ascentHash=recovery.digest(pitch['ascent']['trace']),
                sensitivity=sensitivity,
                pitch=dict(describe(pitch,exact,job,cfg,m),rawHash=key),
                exact=dict(describe(exact,pitch,job,cfg,m),rawHash=base))


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')==study.sources(),'Changed cases')
    ctrl = control(folder)
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = pool.map(calibration,study.PAIRS,timeout=300)
        rows = []
        for pair in study.PAIRS:
            setup = study.transfer(*pair)
            rows.extend(compare(folder,pair,dt,setup) for dt in study.STEPS)
        holds = list(results)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,control=ctrl,calibration=holds,rows=rows,equipmentKg=30,
                validatedRange=None,physicalFit=None,sensorAccuracy=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
