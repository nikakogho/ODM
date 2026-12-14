"""Test the frozen endpoint interpolation on a newly settled 90 kg virtual body."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from scripts import shared_depth as source

ROOT,READ,require,wide,prior = source.ROOT,source.READ,source.require,source.wide,source.prior
V = source.study.V
OUTPUT = 'project/midpoint.json'
PLAN = dict(source.PLAN,kg=[90],variants=['predicted','fixed'],
            scope='Midpoint depth versus zero offset. Interpolate line eyes identically in both. No climb.')


def sources():
    d = READ(source.OUTPUT)
    require(source.sources()==d['sources'] and d['plan']==source.PLAN,'Changed shared frame study')
    return {**d['sources'],source.OUTPUT:sha256((ROOT/source.OUTPUT).read_bytes()).hexdigest(),
            'scripts/midpoint.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def prediction(d,mode,variant):
    require(variant in PLAN['variants'],'Unexpected variant')
    offsets = []
    for kg in (60,120):
        values = [r['offsetMm'] for r in d['rows'] if r['variant']=='translated'
                  and r['kg']==kg and r['mode']==mode]
        require(len(values)==6 and len(set(values))==1,'Missing or variable calibration')
        offsets.append(values[0])
    shift = sum(offsets)/2 if variant=='predicted' else 0.
    return shift,tuple((x,y,z+shift/1000) for x,y,z in d['meanTips'])


def midpoint(a,b):
    """Require all non-eye geometry and equipment to match across the endpoints."""
    out = deepcopy(a)
    check = deepcopy(a)
    require((a['person']['mass_kg'],b['person']['mass_kg'])==(60,120),'Incorrect endpoints')
    out['name'] = 'contact-first-midpoint-90kg'
    out['person']['mass_kg'] = 90.
    check['name'] = b['name']
    check['person']['mass_kg'] = 120.
    for side in ('left','right'):
        key = side+'_eye_lower_local_m'
        out['geometry'][key] = [(x+y)/2 for x,y in zip(a['geometry'][key],b['geometry'][key],strict=True)]
        check['geometry'][key] = b['geometry'][key]
    require(check==b,'Non-interpolated parameters differ')
    return out


def config(folder,mode):
    archived = READ(prior.OUTPUT)['starts']
    pair = []
    for kg in (60,120):
        cfg = READ(folder/'shared'/f'{kg}-0-250.json')['raw']['inputs']
        old, = [a for a in archived if a['kg']==kg and a['mode']==mode]
        require(prior.DIGEST(cfg)==old['inputHash'],'Unrecognized endpoint')
        pair.append(cfg)
    return midpoint(*pair)


def batch(job):
    cfg,mode,step,variant,shift,tips = job
    inputs = prior.inputs
    p = inputs.p
    original = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    dyn,state,eyes,init = inputs.prepare(*original,cfg)
    s = dyn.i22b
    start = dict(mode=mode,kg=90,gearKg=cfg['equipment']['mass_kg'],inputHash=prior.DIGEST(cfg),
                 initialHash=prior.DIGEST(init),bodyHash=prior.DIGEST(state.body_state_26),
                 lengths=[state.projectiles[side].paid_length_m for side in ('left','right')],
                 gates=init['initialization_gates'],ready=init['ready'])
    if not start['ready']:
        return start,[]
    prepared = dyn,state,eyes,init['derived']
    soft = replace(s,wall_stiffness_n_per_m=s.wall_stiffness_n_per_m*PLAN['ratio'])
    original_split = wide.split
    def measure(scene,current,local):
        nonlocal peak,count
        require(scene is s and local==tips,'Unexpected contact inputs')
        wall,loads,error = original_split(soft,current,local)
        count += 1
        if count<=1+5*round(PLAN['seconds']/step):
            peak = max(peak,1000*wall.penetration_m)
        return wall,loads,error

    kin = V._kinematics(s.i21.a5b.body,state.body_state_26)
    _,initial,_ = original_split(soft,kin,tips)
    info = dict(kg=90,mode=mode,initialLoadsN=initial)
    results = []
    for mm in PLAN['shiftsMm']:
        peak,count = 0.,0
        with patch.object(wide,'split',measure):
            r = prior.run(((info,prepared,tips,cfg),step,mm))
        require(count==r['calls'],'Missing contact checks')
        r.update(variant=variant,offsetMm=shift,maxDepthMm=peak)
        results.append(r)
    print(mode,step,variant,[(r['mm'],r['passed'],round(r['minShare'],4)) for r in results],flush=True)
    return start,results


def report(args):
    identity = sources()
    d = READ(source.OUTPUT)
    cfg = {m:config(args[m],m) for m in PLAN['modes']}
    jobs = [(cfg[m],m,dt,v,*prediction(d,m,v))
            for m,dt,v in product(PLAN['modes'],PLAN['dt'],PLAN['variants'])]
    starts,rows = {},[]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        for start,group in pool.map(batch,jobs,timeout=600):
            require(starts.setdefault(start['mode'],start)==start,'Unmatched initial states')
            rows.extend(group)
    require(len(rows)==12*sum(s['ready'] for s in starts.values()) and sources()==identity,'Changed grid')
    return dict(plan=PLAN,sources=identity,starts=starts,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in [*PLAN['modes'],'output']:
        parser.add_argument('--'+k,type=Path,required=True)
    args = parser.parse_args()
    data = report(vars(args))
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
