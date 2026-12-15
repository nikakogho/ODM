"""Recover missing pose coordinates at the hold, floor contact and transfer."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_region_motion as motion

ROOT,read,require = motion.ROOT,motion.read,motion.require
OUTPUT = 'project/nine-hold-state.json'


def record(job):
    root,shape,dt,added = job
    name = shape+'-'+str(round(1e6*dt))
    floor = motion.short.cases.study.r.floor
    require(floor is motion.tall.study.r.floor,'Different floor implementations')
    advance = floor.advance
    hold = round(12/dt)
    idx = -hold-1
    samples = {}
    def capture(ctx,m,q,v,paid,speed,step,mu):
        nonlocal idx
        out,row = advance(ctx,m,q,v,paid,speed,step,mu)
        require(step==dt,'Different time step')
        key = None
        if idx==0:
            key='start'
        elif idx==hold:
            key='top'
        elif idx>hold and row['floor']>0 and 'contact' not in samples:
            key='contact'
        elif round(22/dt)<=idx<round(23/dt) and (
                'transfer' not in samples or row['wall']<samples['transfer']['wallN']):
            key='transfer'
        elif idx==2*hold:
            key='end'
        if key:
            sample = dict(tick=idx,q=q.tolist(),v=v.tolist(),paidM=paid,speed=speed,
                          acceleration=((out-v)/dt).tolist(),floorN=row['floor'],
                          wallN=row['wall'],weakN=row['weak'],pullN=row['pull'],comY=row['com'])
            samples[key]=sample
            if key=='top':
                with (root/(name+'-top.json')).open('x') as fp:
                    json.dump(sample,fp,allow_nan=False)
        idx+=1
        return out,row
    with patch.object(floor,'advance',capture):
        motion.simulate(job)
    with (root/(name+'.json')).open('x') as fp:
        json.dump(samples,fp,allow_nan=False)
    print(name,list(samples),flush=True)


def generate(path):
    path.mkdir(parents=True)
    cfg = motion.gate()
    require(cfg==read(motion.OUTPUT)['gate'] and cfg['accepted'],'Different comparison')
    jobs = [(path,s,t,cfg['enclosureKg']) for t in motion.STEPS for s in motion.SHAPES]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(record,jobs,timeout=600))


def report(folder):
    previous = read(motion.OUTPUT)
    require(motion.sources()==previous['sources'],'Stale trajectory')
    baseline = 'project/nine-twist-hold.json'
    other = read(baseline)
    pins = {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in
            (motion.OUTPUT,baseline,'scripts/nine_hold_state.py','scripts/nine_region_motion.py',
             'scripts/timed_floor.py','scripts/nine_site_stock.py')}
    rows = []
    for source in previous['rows']:
        shape,kg,dt = (source[k] for k in ('shape','kg','dt'))
        t = round(1e6*dt)
        sub = folder/shape/str(t)/str(kg)
        trial = source['trial']
        landing = trial['landing']
        def checked(name,digest):
            data = (sub/f'{name}-{t}.json').read_bytes()
            require(sha256(data).hexdigest()==digest,'Unmatched replay '+name)
            return json.loads(data)
        raw = checked('revised',trial['rawHash'])
        floor = checked('floor',landing['floorHash'])
        samples = read(folder/f'{shape}-{t}.json')
        require(samples['top']==read(folder/f'{shape}-{t}-top.json'),'Changed recording')
        begin = round(12/dt)
        transfer = min((p for p in floor if 22<=p[0]*dt<23),key=lambda p:p[5])
        for k,tick in (('start',0),('top',begin),('contact',landing['firstTick']),
                       ('transfer',transfer[0]),('end',2*begin)):
            s = samples[k]
            require(s['tick']==tick and len(s['q'])==len(s['v'])==len(s['acceleration'])==4,
                    'Wrong record '+k)
            if tick>=begin:
                current = floor[tick-begin]
                require([s[key] for key in ('floorN','wallN','pullN','comY','paidM')]==
                        [current[j] for j in (2,5,8,9,11)] and s['v'][0]==current[10],
                        'Different clock '+k)
        top = samples['top']
        require(raw['ascent']['trace'][-1]['pullN']==top['pullN'],'Ascent mismatch')
        reference, = [v['frozen'] for v in other['rows'] if (v['kg'],v['dt'])==(kg,dt)]
        require(reference['floorHash']==landing['floorHash'] and
                reference['rawHash']==trial['rawHash'],'Different reconstruction')
        pitchError = [top['q'][2]-reference['lowerRad'],
                      top['q'][3]-reference['lowerRad']-reference['jointDeltaRad']]
        rows.append(dict(shape=shape,kg=kg,dt=dt,rawHash=trial['rawHash'],floorHash=landing['floorHash'],
                         samples=samples,pitchErrorRad=pitchError))
    require(len(rows)==4,'Missing cases')
    return dict(sources=pins,rows=rows,scope='Sampled at input to the planar step. Four pose entries '
                'are lower centre height and depth in m and lower and upper pitch angles in rad. '
                'Accelerations are one-step changes of rates divided by the step.',
                lateralState=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh path')
    if args.generate:
        generate(args.folder)
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print([r['pitchErrorRad'] for r in result['rows']])
