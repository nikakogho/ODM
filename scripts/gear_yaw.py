"""Replay the eight heavy turn cases and integrate external yaw at each solver stage."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import allocated_cases, light_gear_cases

runs = light_gear_cases.runs
prior = light_gear_cases.prior
READ,ROOT = prior.READ,prior.ROOT


def run(payload):
    original,folder,task,hashes,which = payload
    study = allocated_cases if which=='allocated' else light_gear_cases
    sub = folder/which
    path = sub/runs.name(task)
    lower = (120*.55+study.PLAN['lowerKg'])/145
    observed = []
    original_evaluate = runs.Roll.evaluate

    def capture(self,s,state,values,context,paid_transport_offset_s=0.):
        result = original_evaluate(self,s,state,values,context,paid_transport_offset_s)
        stage = (self.calls-1)%5
        if stage:
            x = values[0]*lower+values[13]*(1-lower)
            z = values[2]*lower+values[15]*(1-lower)
            torque = result.wall.moment_about_com_n_m[1]
            for side in ['left','right']:
                line = result.lines[side]
                p,d = line['fairlead'],line['direction']
                torque += ((p[2]-z)*d[0]-(p[0]-x)*d[2])*line['tension']
            if len(observed)!=4*self.index+stage-1:
                raise ValueError('Unexpected stage order')
            observed.append(torque)
        return result

    with patch.object(runs.Roll,'evaluate',capture):
        study.run((original,(sub,task,hashes,study.sources(),'shared')))
    raw = READ(path)['raw']
    dt = raw['dt_s']
    frames = {f['tick']:f for f in raw['frames'] if f['elapsed_s']>=1.5}
    j = np.array(list(frames))
    if len(observed)!=4*j[-1] or j[0]!=round(1.5/dt):
        raise ValueError('Incomplete replay')
    steps = np.asarray(observed).reshape(-1,4)
    impulse = np.cumsum(steps@np.array([1.,2.,2.,1.])*dt/6)
    h = np.array([prior.momentum(f,raw['inputs']) for f in frames.values()])
    error = (impulse[j-1]-impulse[j[0]-1])-(h-h[0])
    return dict(mode=which,sign=task[1][1][1],dt=dt,stages=len(observed),
                framesHash=prior.base.low.DIGEST(raw['frames']),sensorsHash=prior.base.low.DIGEST(raw['samples']),
                n=len(j),maxErrorNms=float(max(abs(error))),
                loggedResidualNms=max(s['angular_momentum_residual_n_m_s'] for s in raw['samples']))


def generate(original,folder):
    hashes,grid,_ = runs.inputs()
    folder.mkdir()
    jobs = []
    source = 'scripts/gear_yaw.py'
    identity = sha256((ROOT/source).read_bytes()).hexdigest()
    for mode in ['proportional','allocated']:
        (folder/mode).mkdir()
        for task in grid:
            person,sign,_ = task[1][1][:3]
            if person==120 and sign:
                jobs.append((original,folder,task,hashes,mode))
    if len(jobs)!=8:
        raise ValueError('Different turn grid')
    with ProcessPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run,jobs,timeout=runs.PLAN['batchSeconds']))
    if sha256((ROOT/source).read_bytes()).hexdigest()!=identity or runs.inputs()[0]!=hashes:
        raise ValueError('Changed inputs')
    with (folder/'stages.json').open('x',encoding='utf-8') as fp:
        json.dump(dict(script=identity,rows=results),fp,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['original','folder']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
