"""Predict the initial wall-normal position from the line and contact forces."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from scripts import contact_entry as entry

READ,ROOT,require,prior,wide,V = entry.READ,entry.ROOT,entry.require,entry.prior,entry.wide,entry.V
OUTPUT = 'project/entry-distance.json'
PLAN = dict(entry.PLAN,bracketMm=[-25.,25.],iterations=40,
            scope='Rebuild pre-tension at the position balancing the initial normal force. No ascent.')


def sources():
    d = READ(entry.OUTPUT)
    require(d['sources']==entry.sources() and d['plan']==entry.PLAN,'Changed direct entry')
    return {**d['sources'],entry.OUTPUT:sha256((ROOT/entry.OUTPUT).read_bytes()).hexdigest(),
            'scripts/entry_distance.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def translate(config,mm):
    changed = deepcopy(config)
    changed['geometry']['initial_com_world_m'][2] += mm/1000
    return changed


def balance(evaluate):
    lo,hi = PLAN['bracketMm']
    require(evaluate(lo)<0<evaluate(hi),'Root not bracketed')
    for _ in range(PLAN['iterations']):
        trial = (lo+hi)/2
        if evaluate(trial)<0:
            lo = trial
        else:
            hi = trial
    return (lo+hi)/2


def forces(start,tips,split):
    dyn,state,eyes,derived = start
    s = dyn.i22b
    body = s.i21.a5b
    kin = V._kinematics(body.body,state.body_state_26)
    soft = replace(s,wall_stiffness_n_per_m=s.wall_stiffness_n_per_m*PLAN['ratio'])
    wall,loads,_ = split(soft,kin,tips)
    ports = prior.inputs.energy.PhysicsPorts(eyes,'consistent')
    lines = [ports.line_state(body,k,state.body_state_26,state.projectiles[k]) for k in ('left','right')]
    normal = sum(l['lower_force'][2] for l in lines)
    vertical = sum(l['lower_force'][1] for l in lines)
    weight = derived['total_mass_kg']*body.gravity_m_per_s2
    require(abs(weight-vertical)<1e-6 and normal>0,'Unexpected initial forces')
    moment = wall.moment_about_com_n_m[0]+sum(
        V.cross(V.sub(l['fairlead'],kin['com']),l['lower_force'])[0] for l in lines)
    return dict(lineN=normal,wallN=wall.normal_n,errorN=wall.normal_n-normal,
                pitchNm=moment,paidM=[state.projectiles[k].paid_length_m for k in ('left','right')],
                tensionN=[l['tension'] for l in lines],loadsN=loads)


def batch(job):
    folder,mode,kg,dt = job
    cfg,tips,offset = entry.setup(folder,mode,kg)
    adapt,split = prior.inputs.adapt,wide.split
    prediction = {}
    audit = dict(minPointN=1e9,minShare=1.,checks=0)

    def reposition(dynamic,initial,eyes,control):
        require(not prediction and dict(control,initialization=cfg['initialization'])==cfg,
                'Unexpected control')
        def solve(mm):
            return adapt(dynamic,initial,eyes,translate(control,mm))
        def residual(mm):
            return forces(solve(mm),tips,split)['errorN']
        before = forces(solve(0),tips,split)
        mm = balance(residual)
        rebuilt = solve(mm)
        after = forces(rebuilt,tips,split)
        require(abs(after['errorN'])<1e-6,'Unbalanced start')
        prediction.update(before=before,after=after,shiftMm=mm,adjustedHash=prior.DIGEST(translate(cfg,mm)))
        return rebuilt

    def measure(scene,kin,local):
        wall,loads,error = split(scene,kin,local)
        if audit['checks']<=5*round(PLAN['seconds']/dt):
            audit['minPointN'] = min(audit['minPointN'],min(loads))
            audit['minShare'] = min(audit['minShare'],prior.share(loads))
        audit['checks'] += 1
        return wall,loads,error

    with patch.object(prior.inputs,'adapt',reposition),patch.object(wide,'split',measure), \
         patch.object(entry,'setup',return_value=(cfg,tips,offset)):
        r = entry.batch(job)
    require(audit['checks']==r['calls'] and prediction['after']['loadsN']==r['startN'],
            'Predicted contact differs from simulation')
    return dict(r,**prediction,**audit)


def report(args):
    identity = sources()
    jobs = [(args[m],m,k,t) for m,k,t in product(PLAN['modes'],PLAN['kg'],PLAN['dt'])]
    with ProcessPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(batch,jobs,timeout=600))
    require(len(results)==18 and sources()==identity,'Changed inputs')
    return dict(plan=PLAN,sources=identity,rows=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in [*PLAN['modes'],'output']:
        parser.add_argument('--'+k,type=Path,required=True)
    args = parser.parse_args()
    data = report(vars(args))
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
