"""Test a zero-gap start under full line support. Screen the free trajectory for floor conflicts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import start_floor as floor

read,ROOT,require,h = floor.read,floor.ROOT,floor.require,floor.hold
OUTPUT = 'project/level-hold.json'
PLAN = dict(drawings=['tall','middle','short'],kg=[60,90,120],steps=[.001,.0005],seconds=4,
            equipmentKg=30,groundMm=0,zeroMm=1e-6)


def sources():
    prior = read(floor.OUTPUT)
    require(prior['sources']==floor.sources() and prior['groundMm']==0.,'Changed geometry')
    return {**prior['sources'],floor.OUTPUT:sha256((ROOT/floor.OUTPUT).read_bytes()).hexdigest(),
            'scripts/level_hold.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def elevation(cfg,kg,feet,states):
    R = floor.frame.registration(kg)[0]
    points = np.asarray(feet)@R.T+1000*np.array(cfg['body']['lower_com_to_joint_local_m'])
    up = np.array([floor.frame.g.fit.rotation(dict(body_state_26=v))[:,1] for v in states])
    base = 1000*np.array([v[1] for v in states])
    return floor.min_gap(points,up,base)


@lru_cache(maxsize=1)
def reference():
    p = h.run.inputs.p
    return p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))


def level(cfg,kg,feet):
    # Before the four-second hold the initial orientation is fixed by the reference.
    original = reference()[:3]
    def gap(config):
        initial = h.run.inputs.adapt(*original,config)[1]
        return elevation(config,kg,feet,[initial.body_state_26])[:,0]
    start = gap(cfg)
    changed = deepcopy(cfg)
    changed['geometry']['initial_com_world_m'][1] -= float(start.min())/1000
    require(abs(gap(changed)).max()<PLAN['zeroMm'],'Initial feet not on floor')
    return changed,float(start.min())


def run(job):
    kg,dt,name,feet = job
    integrator = h.run.inputs.p.yoke.i22b
    advance = integrator._rk4_step
    states = []
    def record(scene,state,*args,**kwargs):
        # Exclude the smaller steps in the subsequent acceleration audit.
        if args[1]==dt:
            states.append(tuple(state.body_state_26))
        return advance(scene,state,*args,**kwargs)
    with h.run.replay.inputs() as dirs:
        cfg = h.config(dirs['reference'],kg,dt)
    changed,down = level(cfg,kg,feet)
    # Isolate the tested hold from the earlier reference reconstruction.
    with patch.object(h.run.inputs.p,'prepare_reference',return_value=reference()), \
         patch.object(h,'config',return_value=changed),patch.object(integrator,'_rk4_step',record):
        start,r = h.prepare((kg,dt))
    states.append(tuple(start[1].body_state_26))
    require(len(states)==round(PLAN['seconds']/dt)+1 and abs(start[0].i22b.ground_plane_y_m)<1e-10,
            'Changed hold sampling or floor')
    soles = elevation(changed,kg,feet,states)
    require(abs(soles[:,0]).max()<PLAN['zeroMm'] and np.max(abs(soles[0]-soles[1]))<PLAN['zeroMm'],
            'Unexpected asymmetry or shift')
    y = soles.min(0)
    negative = np.flatnonzero(y<-PLAN['zeroMm'])
    original, = [v for v in read(h.OUTPUT)['rows'] if (v['kg'],v['dt'])==(kg,dt)]
    require(r['inputHash']!=original['inputHash'] and r['adjustedHash']!=original['adjustedHash'] and
            r['endHash']!=original['endHash'],'Reused original')
    return dict(kg=kg,dt=dt,profile=name,downMm=down,shiftMm=r['shiftMm'],inputHash=r['adjustedHash'],
                endHash=r['endHash'],wallContinuous=r['continuous'],minShare=r['minShare'],
                checks=r['checks'],peakUse=r['peakUse'],gates=r['gates'],pitchNm=r['after']['pitchNm'],
                lineChangeMm=[1000*(a-b) for a,b in zip(r['after']['paidM'],original['after']['paidM'],strict=True)],
                startMm=float(y[0]),endMm=float(y[-1]),lowMm=float(y.min()),highMm=float(y.max()),
                lowS=float(y.argmin()*dt),highS=float(y.argmax()*dt),
                firstBelowS=float(negative[0]*dt) if len(negative) else None,
                samplesMm=[round(float(v),6) for v in y[::round(.05/dt)]])


def report():
    identity = sources()
    shapes = floor.shapes()
    jobs = [(kg,dt,name,shapes[name]['dense']) for dt,kg,name in
            product(PLAN['steps'],PLAN['kg'],PLAN['drawings'])]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(run,jobs,timeout=600))
    require(identity==sources(),'Changed simulation')
    return dict(sources=identity,plan=PLAN,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
