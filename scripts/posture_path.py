"""Compare the static transfer to the original two-segment body and four-point wall."""
import argparse
from dataclasses import asdict
from functools import lru_cache
from hashlib import sha256
import json
from math import cos, sin, degrees, atan2
from pathlib import Path

import numpy as np

from scripts import pitch_balance as pitch

prior,read,ROOT,h,require = pitch.prior,pitch.read,pitch.ROOT,pitch.h,pitch.require
base,V = prior.base,prior.V
OUTPUT = 'project/posture-path.json'
STEPS = 200


def sources():
    require(prior.sources()==read(prior.OUTPUT)['sources'],'Changed starting geometry')
    return {**prior.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (prior.OUTPUT,'scripts/pitch_balance.py','scripts/posture_path.py')}}


def quaternion(angle):
    return (cos(angle/2),sin(angle/2),0.,0.)


def validate(scene,state,eyes,feet,R,q,f,ground_z=0.):
    # Rebuild both segments in world coordinates. The kernel supplies the
    # joint reaction and relative rotation law, including gravity on both bodies.
    a = scene.i21.a5b
    body = a.body
    pl = (0.,q['y'],q['z'])
    ql,qu = quaternion(q['lower']),quaternion(q['upper'])
    hinge = V.add(pl,V.rotate(ql,body.lower_com_to_joint_local_m))
    pu = V.add(hinge,V.rotate(qu,body.joint_to_upper_com_local_m))
    zero = (0.,0.,0.)
    y = V._pack(pl,ql,zero,zero,pu,qu,zero,zero)
    kin = V._kinematics(body,y)
    tips = read_tips()
    wall,loads,_ = base.wide.split(scene,kin,tips)
    require(not wall.saturated and max(abs(x+y0-z) for x,y0,z in
            zip(loads[::2],loads[1::2],q['rows'],strict=True))<1e-7,'Wall disagreement')
    # Vertical force share specifies external forces, without commanding a drive.
    # Directions use the original virtual attachment positions.
    ports = h.run.inputs.energy.PhysicsPorts(eyes,'consistent')
    lines = [ports.line_state(a,k,y,state.projectiles[k]) for k in ('left','right')]
    force = V.add(wall.force_n,(0.,q['ground'],ground_z))
    moment = V.add(wall.torque_about_lower_n_m,(-q['ground']*q['contact']-ground_z*q['y'],0.,0.))
    tension = f*body.total_mass_kg*body.gravity_m_per_s2/sum(v['direction'][1] for v in lines)
    for v in lines:
        pull = V.scale(v['direction'],tension)
        force = V.add(force,pull)
        moment = V.add(moment,V.cross(V.sub(v['fairlead'],pl),pull))
    check = V.body_derivative(body,y,lower_force_n=force,lower_torque_n_m=moment)
    d = check.derivative
    linear = max(V.norm(d[7:10]),V.norm(d[20:23]))
    angular = max(V.norm(d[10:13]),V.norm(d[23:26]))
    require(max(linear,angular)<1e-6 and check.joint_position_gap_m<1e-9,'Unbalanced body')
    B = np.array([V.rotate(ql,v) for v in np.eye(3)])
    sole = feet@R.T@B+np.asarray(hinge)
    require(np.max(abs(sole[:,:,1].min(1)))<1e-9,'Unexpected sole height')
    for side in sole:
        active = side[side[:,1]<1e-9,2]-pl[2]
        require(active.min()-1e-8<=q['contact']<=active.max()+1e-8,'Contact outside foot')
    return linear,angular,abs(check.joint_torque_upper_n_m[0]),wall.utilization


@lru_cache(maxsize=1)
def read_tips():
    return tuple(map(tuple,read(h.entry.mid.source.OUTPUT)['meanTips']))


def fixed_check(model,ref,initial):
    a,b = (2*atan2(initial[i+1],initial[i]) for i in (3,16))
    for point in ref['points']:
        f = point['share']
        q = model.solve(a,f,int(a>=model.flat),upper=b)
        require(abs(q['normal']-point['wallN'])<1e-6 and
                abs(abs(q['pitch'])-point['unbalancedNm'])<1e-6,'Changed fixed control')


def record(model,q,i):
    # Track the same two material points, separately from centre of pressure.
    feet = [1000*(q['z']+pitch.turn(model.lower,q['lower'])[1]+pitch.turn(v,q['lower']-model.flat)[1])
            for v in model.sole]
    return dict(i=i,edge=q['mode'],tiltDeg=degrees(q['lower']-model.flat),upperDeg=degrees(q['upper']),
                comYmm=1000*q['y'],comZmm=1000*q['z'],footZmm=feet,
                pressureMm=1000*(q['contact']-q['centre']) if q['ground'] else None,
                groundN=q['ground'],rowsN=q['rows'])


def summarize(rows):
    first = next(r['i'] for r in rows if min(r['rowsN'])>1e-6)
    lift = next(r['i'] for r in rows if r['edge']!='flat')
    require(all(min(r['rowsN'])>1e-6 for r in rows[first:]),'Later row loss')
    require(all(r['edge']==rows[-1]['edge'] for r in rows[lift:]),'Multiple contact switches')
    positions = np.array([r['footZmm'] for r in rows])
    jumps = np.abs(np.diff([[r['tiltDeg'],r['upperDeg']] for r in rows],axis=0))
    return dict(firstBoth=first,firstEdge=lift,edge=rows[-1]['edge'],
                travelMm=np.ptp(positions,axis=0).tolist(),maxStepDeg=float(jumps.max()),
                maxFootStepMm=float(np.abs(np.diff(positions,axis=0)).max()))


def case(cfg,original,shapes,ref):
    kg,name = ref['kg'],ref['profile']
    R = pitch.floor.frame.registration(kg)[0]
    dyn,state,eyes,_ = h.run.inputs.adapt(*original,cfg)
    scene = base.replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*base.PLAN['ratio'])
    a = scene.i21.a5b
    anchor = h.run.inputs.energy.PhysicsPorts(eyes,'consistent').line_state(
        a,'left',state.body_state_26,state.projectiles['left'])['attachment']
    m = pitch.model(kg,name,shapes,cfg,anchor)
    require(abs(a.body.joint_limit_local_rad[0]-m.limit)<1e-9 and
            a.body.joint_stiffness_local_n_m_per_rad[0]==m.spring and scene.wall_stiffness_n_per_m/2==m.stiffness
            and abs(a.body.upper_mass_kg-m.upperMass)<1e-9,'Changed static law')
    fixed_check(m,ref,state.body_state_26)
    rows,checks = [],[]
    feet = np.array(shapes[name]['dense'])/1000
    for i in range(STEPS+1):
        f = i/STEPS
        q = m.balance(f)
        checks.append(validate(scene,state,eyes,feet,R,q,f))
        rows.append(record(m,q,i))
    maxima = np.max(checks,axis=0)
    summary = summarize(rows)
    coarse = summarize(rows[::2])
    keys = {0,STEPS,summary['firstBoth'],summary['firstEdge']}
    return dict(kg=kg,profile=name,model=asdict(m),summary=summary,coarse=coarse,
                maxLinear=float(maxima[0]),maxAngular=float(maxima[1]),peakJointNm=float(maxima[2]),
                peakWallUse=float(maxima[3]),samples=[r for r in rows if r['i']%10==0 or
                r['i'] in keys or r['i']+1 in keys])


def report():
    identity = sources()
    shapes = pitch.floor.shapes()
    original = prior.hold.reference()[:3]
    results = []
    with h.run.replay.inputs() as dirs:
        for r in read(prior.OUTPUT)['cases']:
            cfg = h.config(dirs['reference'],r['kg'],.001)
            results.append(case(cfg,original,shapes,r))
    require(sources()==identity,'Changed sources')
    return dict(sources=identity,steps=STEPS,cases=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
