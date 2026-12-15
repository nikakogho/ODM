"""Six external equilibrium equations at a frozen 12 s return-model posture."""
import argparse
from hashlib import sha256
import json
from math import sin, cos
from pathlib import Path

import numpy as np

from scripts.nine_lateral_split import ROOT, read, require

OUTPUT = 'project/nine-twist-hold.json'
MOTION = 'project/nine-region-motion.json'
BIAS = 'project/nine-region-bias.json'
STEP = 1.e-6
TOL = 1.e-8
RCOND = 1.e-10


def rotation(angles):
    """World-axis pitch then yaw then roll, measured from the archived hold."""
    p,y,r = angles
    rx = [[1,0,0],[0,cos(p),-sin(p)],[0,sin(p),cos(p)]]
    ry = [[cos(y),0,sin(y)],[0,1,0],[-sin(y),0,cos(y)]]
    rz = [[cos(r),-sin(r),0],[sin(r),cos(r),0],[0,0,1]]
    return np.asarray(rz)@ry@rx


def state(frozen,bias,q):
    """Forces and moments about the displaced eye midpoint. SI except bias (kg mm)."""
    R = rotation(q[3:])
    shift = np.asarray(q[:3])
    eyes = np.asarray(frozen['eyes'])@R.T
    spans = np.asarray(frozen['anchors'])-shift-eyes
    lengths = np.linalg.norm(spans,axis=1)
    tensions = frozen['lineK']*np.maximum(0.,lengths-frozen['paidM'])
    lines = (tensions/lengths)[:,None]*spans
    tips = np.asarray(frozen['tips'])@R.T
    depth = tips[:,2]+shift[2]-frozen['wallZ']
    normals = np.clip(frozen['wallK']*depth,0.,frozen['wallCap'])
    wall = np.zeros_like(tips)
    wall[:,2] = -normals
    M,g = frozen['totalKg'],frozen['gravity']
    local = np.asarray(frozen['com'])+[bias*.001/M,0,0]
    centre = R@local
    weight = np.array([0.,-M*g,0.])
    force = lines.sum(axis=0)+wall.sum(axis=0)+weight
    torque = (np.cross(eyes,lines).sum(axis=0)+np.cross(tips,wall).sum(axis=0)
              +np.cross(centre,weight))
    return dict(residual=np.r_[force,torque].tolist(),linesN=lines.tolist(),
                lengthsM=lengths.tolist(),pullsN=tensions.tolist(),wallN=normals.tolist(),
                contactDepthM=depth.tolist(),centreArmM=centre.tolist(),
                gravityNm=np.cross(centre,weight).tolist())


def jacobian(frozen,bias,q):
    def error(p):
        return np.array(state(frozen,bias,p)['residual'])
    return np.column_stack([(error(q+e)-error(q-e))/(2*STEP) for e in STEP*np.eye(6)])


def solve(frozen,bias):
    q = np.zeros(6)
    stop = None
    for n in range(11):
        current = state(frozen,bias,q)
        err = np.array(current['residual'])
        J = jacobian(frozen,bias,q)
        sv = np.linalg.svd(J,compute_uv=False)
        rank = int(sum(sv>sv[0]*RCOND))
        if rank<6:
            stop = 'Rank deficient local derivative'
        elif np.max(abs(err))<=TOL:
            if min(current['pullsN'])<=0:
                stop = 'Slack line'
            elif min(current['wallN'])<=0:
                stop = 'Wall point unloaded'
            elif max(current['wallN'])>=frozen['wallCap']:
                stop = 'Wall cap reached'
            break
        elif n==10:
            stop = 'No local equilibrium in ten updates'
        if stop:
            break
        delta = np.linalg.solve(J,-err)
        if np.max(abs(q+delta))>.01:
            stop = 'Outside local search'
            break
        q += delta
    return dict(momentKgMm=bias,q=q.tolist(),rank=rank,singular=sv.tolist(),
                updates=n,ok=stop is None,stop=stop,**current)


def joint(frozen,bias,q):
    # The inferred first moment comes from the upper boxes. A frozen-angle
    # body can supply extra joint torque that the original spring cannot.
    R = rotation(q[3:])
    mass = frozen['upperMass']
    arm = R@(np.asarray(frozen['upperArm'])+[bias*.001/mass,0,0])
    gravity = np.cross(arm,[0.,-mass*frozen['gravity'],0.])
    spring = -frozen['spring']*frozen['jointDeltaRad']*R[:,0]
    extra = -(gravity+spring)
    return dict(upperGravityNm=gravity.tolist(),upperSpringNm=spring.tolist(),
                extraConstraintNm=extra.tolist(),maxAbsNm=float(max(abs(extra))),
                springOnlyOk=bool(max(abs(extra))<=TOL))


def check_wall(frozen,case):
    wall = read('simulation/scenarios/integration_i2_supported_transition_3d.json')['wall_contact']
    tips = np.asarray(frozen['tips'])@rotation(case['q'][3:]).T
    normals = np.asarray(case['wallN'])
    if normals.sum()==0:
        return None
    centre = np.average(tips,axis=0,weights=normals)
    offset = centre[:2]-np.array(case['centreArmM'][:2])
    use = max(abs(offset[0])/wall['contact_half_width']['value'],
              abs(offset[1])/wall['contact_half_height']['value'],max(normals)/frozen['wallCap'])
    return dict(offsetXY=offset.tolist(),usage=float(use))


def evaluate(frozen,bias):
    initial = state(frozen,0.,np.zeros(6))
    cases = []
    for m in (0.,bias,-bias):
        result = solve(frozen,m)
        result['joint'] = joint(frozen,m,result['q'])
        result['wallCentre'] = check_wall(frozen,result)
        if result['ok'] and result['wallCentre']['usage']>=1:
            result.update(ok=False,stop='Wall pressure centre outside model')
        cases.append(result)
    zero,pos,neg = cases
    parity = np.array([-1,1,1,1,-1,-1])
    gap = np.array(pos['q'])*parity-neg['q']
    centered = float(max(abs(np.array(zero['q'])[parity<0])))
    match = float(max(abs(gap)))
    tested = all(c['ok'] for c in cases)
    return dict(frozen=frozen,initial=initial,cases=cases,reflectedMax=match,
                centeredMax=centered,controlsOk=bool(tested and max(centered,match)<1.e-9))


def sources():
    from scripts.nine_twist_input import INPUTS
    names = (*INPUTS,'project/contact-entry.json','project/nine-lateral.json',BIAS,'project/nine-roll-hold.json','project/nine-lateral-split.json',
             'scripts/nine_twist_hold.py','scripts/nine_twist_input.py','scripts/nine_roll_hold.py',
             'scripts/nine_wall_range.py','scripts/nine_lateral_split.py','scripts/timed_floor.py',
             'scripts/contact_rows.py','scripts/wide_contact_cases.py','scripts/foot_response.py',
             'simulation/configs/contact-fixture-v1.json',
             'simulation/src/odm_sim/stage12a2_energy_ports.py',
             'simulation/src/odm_sim/stage08a_multibody_3d.py')
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in names}


def report(root):
    from scripts import nine_twist_input as capture, nine_region_motion as original
    pin = sources()
    motion = read(MOTION)
    require(motion['sources']==original.sources(),'Changed 10 m archive')
    side = read(BIAS)
    require(side['sources'][MOTION]==pin[MOTION] and abs(side['lateralKgMm']-65.8)<1.e-12,
            'Changed bias')
    rows = []
    for ref in motion['rows']:
        shape,kg,dt = (ref[k] for k in ('shape','kg','dt'))
        frozen = capture.load(root,shape,dt)
        require(frozen['rawHash']==ref['trial']['rawHash']
                and frozen['floorHash']==ref['trial']['landing']['floorHash']
                and abs(frozen['totalKg']-kg-ref['trial']['gearKg'])<1.e-9,
                'Unmatched hold')
        rows.append(dict(shape=shape,kg=kg,dt=dt,**evaluate(frozen,65.8)))
    require(len(rows)==4 and sources()==pin,'Changed trial')
    return dict(sources=pin,rows=rows,tolerance=TOL,rankRatio=RCOND,differenceStep=STEP,
                localLimit=.01,scope='External balance only at 12 s with frozen relative angles. '
                'q is x, y, z in metres followed by pitch, yaw, roll in radians. '
                'Residual is Fx Fy Fz in N then Mx My Mz in N m at the moving eye midpoint.',
                dynamicBalance=None,physicalFit=None,stability=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
