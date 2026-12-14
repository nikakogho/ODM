"""Compare virtual contact stiffness after matching each prepared start's wall loads."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import start_shift as prior

ROOT,READ,V,wide,require = prior.ROOT,prior.READ,prior.V,prior.wide,prior.require
OUTPUT = 'project/soft-contact.json'
PLAN = dict(modes=['reference','allocated'],kg=[60,120],dt=[.001,.0005],shiftsMm=[0,-2,2],
            ratio=.5,seconds=4,share=.1,scope='Recalibrate once per balanced start. No ascent.')


def sources():
    old = READ(prior.OUTPUT)
    require(prior.sources()==old['sources'] and old['plan']==prior.PLAN,'Changed controls')
    return {**old['sources'],prior.OUTPUT:sha256((ROOT/prior.OUTPUT).read_bytes()).hexdigest(),
            'scripts/soft_contact.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def match(s,kin,tips,ratio):
    """Lengthen each row along the initial wall normal, then keep it fixed to the body."""
    require(0<ratio<=1,'Only positive stiffness up to baseline')
    old = wide.model.world_points(kin,tips)
    offsets = [(z-s.wall_plane_z_m)*(1/ratio-1) for _,_,z in old]
    require(all(d>=0 for d in offsets),'Expected compressed contacts')
    moved = tuple(V.add(t,V.rotate(V.quat_conjugate(kin['ql']),(0.,0.,d)))
                  for t,d in zip(tips,offsets,strict=True))
    soft = replace(s,wall_stiffness_n_per_m=ratio*s.wall_stiffness_n_per_m)
    a,loads,_ = wide.split(s,kin,tips)
    b,new,_ = wide.split(soft,kin,moved)
    np.testing.assert_allclose(loads,new,rtol=0,atol=1e-8)
    err = wide.rows.wrench_error(a,b)
    require(err<wide.rows.LIMITS['initial_wrench_tolerance_si'],'Changed initial load')
    points = wide.model.world_points(kin,moved)
    np.testing.assert_allclose(np.array(points)[:,:2],np.array(old)[:,:2],rtol=0,atol=1e-10)
    return soft,moved,dict(offsetMm=[1000*d for d in offsets],tips=moved,
                           depthMm=[1000*(z-s.wall_plane_z_m) for _,_,z in points],
                           loadsN=new,wrenchError=err,stiffness=soft.wall_stiffness_n_per_m,
                           damping=soft.wall_damping_n_s_per_m)


def batch(job):
    folder,mode,kg,step = job
    p = prior.inputs.p
    original = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    info,prepared,tips,cfg = prior.prepare((original,folder,mode,kg))
    controls = READ(prior.OUTPUT)
    baseline, = [r for r in controls['starts'] if r['mode']==mode and r['kg']==kg]
    require(info==baseline,'Changed initial state')
    dyn,state,_,_ = prepared
    s = dyn.i22b
    kin = V._kinematics(s.i21.a5b.body,state.body_state_26)
    soft,moved,initial = match(s,kin,tips,PLAN['ratio'])
    initial.update(mode=mode,kg=kg,startHash=info['startHash'])
    original_split = wide.split
    def measure(scene,current,local):
        nonlocal peak,count
        require(scene is s and local==moved,'Unexpected contact inputs')
        wall,loads,error = original_split(soft,current,local)
        count += 1
        if count<=1+5*round(PLAN['seconds']/step):
            peak = max(peak,1000*wall.penetration_m)
        return wall,loads,error

    results = []
    for mm in PLAN['shiftsMm']:
        peak,count = 0.,0
        with patch.object(wide,'split',measure):
            r = prior.run(((info,prepared,moved,cfg),step,mm))
        require(count==r['calls'] and peak>0,'Incomplete contact audit')
        old, = [v for v in controls['rows'] if (v['mode'],v['kg'],v['dt'],v['mm'])==(mode,kg,step,mm)]
        r.update(maxDepthMm=peak,originalPassed=old['passed'])
        results.append(r)
        if not r['passed']:
            break
    print(mode,kg,step,[(v['mm'],v['passed'],round(v['minShare'],4)) for v in results],flush=True)
    return initial,results


def report(args):
    identity = sources()
    jobs = [(args[m],m,k,t) for m,k,t in product(PLAN['modes'],PLAN['kg'],PLAN['dt'])]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        batches = list(pool.map(batch,jobs,timeout=600))
    starts,rows = [],[]
    for start,group in batches:
        if not starts or starts[-1]!=start:
            starts.append(start)
        rows.extend(group)
    require(len(starts)==4 and sources()==identity,'Mismatched starts or sources')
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
