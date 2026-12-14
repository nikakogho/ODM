"""Compare one fixed virtual frame with one adjustable depth at each prepared start."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import soft_contact as study

prior,wide,READ,ROOT,require = study.prior,study.wide,study.READ,study.ROOT,study.require
OUTPUT = 'project/shared-depth.json'
PLAN = dict(study.PLAN,variants=['fixed','translated'],
            scope='Mean body-local row centres. Translate both along local Z to the target mean Z.')


def sources():
    d = READ(study.OUTPUT)
    require(study.sources()==d['sources'] and d['plan']==study.PLAN,'Changed calibration')
    return {**d['sources'],study.OUTPUT:sha256((ROOT/study.OUTPUT).read_bytes()).hexdigest(),
            'scripts/shared_depth.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def layout(starts,mode,kg,variant):
    target, = [s for s in starts if (s['mode'],s['kg'])==(mode,kg)]
    require(variant in PLAN['variants'],'Unknown variant')
    tips = np.mean([s['tips'] for s in starts],axis=0)
    tips[:,0] = 0.
    dz = float(np.mean(np.array(target['tips'])[:,2])-tips[:,2].mean()) if variant=='translated' else 0.
    tips[:,2] += dz
    return tuple(map(tuple,tips.tolist())),1000*dz


def batch(job):
    folder,mode,kg,dt = job
    p = prior.inputs.p
    original = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    info,prepared,tips,cfg = prior.prepare((original,folder,mode,kg))
    dyn,state,_,_ = prepared
    s = dyn.i22b
    kin = study.V._kinematics(s.i21.a5b.body,state.body_state_26)
    soft,matched,_ = study.match(s,kin,tips,PLAN['ratio'])
    starts = READ(study.OUTPUT)['starts']
    base, = [a for a in starts if a['mode']==mode and a['kg']==kg]
    np.testing.assert_allclose(matched,base['tips'],rtol=0,atol=1e-12)
    original_split = wide.split

    def measure(scene,current,local):
        nonlocal peak,count
        require(scene is s and local==proposed,'Unexpected contact inputs')
        wall,loads,error = original_split(soft,current,local)
        count += 1
        if count<=1+5*round(PLAN['seconds']/dt):
            peak = max(peak,1000*wall.penetration_m)
        return wall,loads,error

    results = []
    for variant in PLAN['variants']:
        proposed,offset = layout(starts,mode,kg,variant)
        _,initial,_ = original_split(soft,kin,proposed)
        # Only change the zero-shift force assertion. The dynamic state is unchanged.
        compare = dict(info,initialLoadsN=initial)
        for mm in PLAN['shiftsMm']:
            peak,count = 0.,0
            with patch.object(wide,'split',measure):
                r = prior.run(((compare,prepared,proposed,cfg),dt,mm))
            require(count==r['calls'],'Missing checks')
            r.update(variant=variant,offsetMm=offset,maxDepthMm=peak)
            results.append(r)
    print(mode,kg,dt,[(r['variant'],r['mm'],r['passed'],round(r['minShare'],3)) for r in results],flush=True)
    return results


def report(args):
    identity = sources()
    jobs = [(args[m],m,k,t) for m,k,t in product(PLAN['modes'],PLAN['kg'],PLAN['dt'])]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        results = [r for group in pool.map(batch,jobs,timeout=600) for r in group]
    require(len(results)==48 and sources()==identity,'Incomplete grid or changed sources')
    fixed,_ = layout(READ(study.OUTPUT)['starts'],'reference',60,'fixed')
    return dict(plan=PLAN,sources=identity,meanTips=fixed,rows=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in [*PLAN['modes'],'output']:
        parser.add_argument('--'+k,type=Path,required=True)
    args = parser.parse_args()
    data = report(vars(args))
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
