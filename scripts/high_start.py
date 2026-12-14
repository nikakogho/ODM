"""Unoccupied settling only. Forces act at the new virtual points with unchanged gear inertia."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import rear_start as prior

READ,ROOT,V = prior.READ,prior.ROOT,prior.V
OUTPUT = 'project/high-start.json'


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed settling inputs')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            [prior.OUTPUT,'project/high-paths.json','scripts/high_start.py']}


def run(payload):
    job,f,ref,(rise,rear,step) = payload
    kg = ref['kg']
    control, = [v for v in READ(prior.OUTPUT)['rows'] if v['kg']==kg and
                v['riseMm']==300 and v['rearMm']==0]
    if rise==300:
        test = prior.run(payload)
        if json.loads(json.dumps(test))!=control:
            raise ValueError('Changed 300 mm control')
        return test
    if (rise,rear)!=(450,0):
        raise ValueError('Unsupported comparison')
    p = np.array([f['lines'][s]['eye_m'] for s in prior.SIDES])
    eyes = p+.3*prior.r.geo.arrays([f])[2][0]
    ends = np.array(control['ends'])
    ray = ends-eyes
    target = eyes+.15*ray/ray[:,1:2]
    right = READ('project/high-paths.json')['cases']['450'][str(kg)]['right']
    np.testing.assert_allclose(1000*(target-p.mean(0)),[[-right[0],*right[1:]],right],rtol=0,atol=1e-7)
    original = prior.move
    def change(cfg,frame,h,z,dt):
        changed = original(cfg,frame,0,0,dt)
        q = V.quat_normalize(frame['body_state_26'][3:7])
        for side,shift in zip(prior.SIDES,target-p,strict=True):
            key = side+'_eye_lower_local_m'
            delta = V.rotate(V.quat_conjugate(q),tuple(map(float,shift)))
            changed['geometry'][key] = list(V.add(cfg['geometry'][key],delta))
        return changed
    def balance(frame,height,weight,h,z,actual):
        np.testing.assert_allclose(ends,actual,rtol=0,atol=1e-10)
        line = ends-target
        force = .5*weight*line/line[:,1:2]
        moment = np.cross(target-frame['com_m'],force).sum(0)
        static = control['static']
        np.testing.assert_allclose(force.sum(0),[0,weight,static['normalN']],rtol=0,atol=1e-7)
        np.testing.assert_allclose(moment,[static['pitchNm'],0,0],rtol=0,atol=1e-7)
        return dict(static,riseMm=h)
    with patch.object(prior,'move',change),patch.object(prior,'static',balance):
        result = prior.run(payload)
    result['referenceM'] = target.tolist()
    if result['ready']:
        result['driftMm'] = float(1000*np.linalg.norm(np.array(result['eyeM'])-target,axis=1).max())
    return result


def report(folder):
    identity = sources()
    _,grid,_ = prior.r.runs.inputs()
    jobs = []
    for kg in (60,120):
        f,ref = prior.reference(folder,kg)
        job, = [t for t in grid if t[1][1][:3]==(kg,0,.00025)]
        jobs.extend((job,f,ref,case) for case in [(300,0,1),(450,0,1),(450,0,.5)])
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(run,jobs))
    if sources()!=identity:
        raise ValueError('Changed inputs')
    return dict(sources=identity,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.original)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
