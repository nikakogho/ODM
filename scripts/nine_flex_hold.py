"""Balance both segments statically near each recorded suspended pose."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import nine_twist_hold as rigid
from simulation.src.odm_sim import stage08a_multibody_3d as native

ROOT,read,require = rigid.ROOT,rigid.read,rigid.require
OUTPUT = 'project/nine-flex-hold.json'
STATES = 'project/nine-hold-state.json'
BODY = 'simulation/scenarios/stage_08a_multibody_3d.json'
ZERO = (0.,0.,0.)
STEP,TOL,RCOND = rigid.STEP,rigid.TOL,rigid.RCOND


@lru_cache(maxsize=1)
def model():
    return native.load_stage08a_scenario(ROOT/BODY)


def rx(a):
    return rigid.rotation([a,0.,0.])


def geometry(old,top):
    """Replace the inferred longitudinal position with the exact 12 s sample."""
    kg,dt = old['kg'],old['dt']
    trial, = [r['trial'] for r in read(rigid.MOTION)['rows'] if (r['kg'],r['dt'])==(kg,dt)]
    f = old['frozen']
    b = trial['body']
    y,z,lower,upper = top['q']
    require(top['tick']==round(12/dt) and top['floorN']==0 and
            (top['pullN'],top['paidM'],top['wallN'],top['weakN'])==
            (f['pullN'],f['paidM'],f['wallN'],f['weakRowN']),'Different 12 s input')
    require(abs(lower-f['lowerRad'])<1.e-9 and
            abs(upper-lower-f['jointDeltaRad'])<1.e-9,'Pitch reconstruction mismatch')
    layout, = [r['model'] for r in read('project/posture-path.json')['cases']
               if (r['kg'],r['profile'])==(kg,old['shape'])]
    joint = rx(lower-f['lowerRad'])@f['joint']
    leg = joint-rx(lower)@b['lowerCentre']
    origin = np.array([0.,y,z])-leg
    torso = rx(upper)@b['upperCentre']
    com = (b['lowerKg']*leg+b['upperKg']*(joint+torso))/b['totalKg']
    require(abs(origin[1]+com[1]-top['comY'])<1.e-10,'Height mismatch')
    tips = np.asarray(f['tips'])@rx(lower-f['lowerRad']).T
    wall = layout['wall']-origin[2]
    anchors = [[a[0],layout['anchor'][0]-origin[1],layout['anchor'][1]-origin[2]]
               for a in f['anchors']]
    require(abs(wall-f['wallZ'])<1.e-5 and f['spring']==model().joint_stiffness_local_n_m_per_rad[0],
            'Depth or stiffness mismatch')
    exact = {key:f[key] for key in ('eyes','kg','shape','dt','totalKg','gravity','upperMass',
             'rawHash','floorHash','paidM','lineK','wallK','wallCap','wallN','weakRowN','pullN')}
    return dict(exact,anchors=anchors,originM=origin.tolist(),joint=joint.tolist(),
                com=com.tolist(),upperArm=torso.tolist(),tips=tips.tolist(),wallZ=wall,
                lowerRad=lower,jointDeltaRad=upper-lower,depthCorrectionM=wall-f['wallZ'])


def orientation(w):
    return native.quat_from_axis_angle(tuple(w),float(np.linalg.norm(w)))


def state(frozen,bias,q):
    """Total external balance about the eyes plus upper moments about the joint."""
    q = np.asarray(q)
    R = rigid.rotation(q[3:6])
    p,y,r = q[3:6]
    alpha = frozen['lowerRad']
    delta = frozen['jointDeltaRad']
    relative = q[6:]+[delta,0.,0.]
    ql = native.quat_mul(orientation([0.,0.,r]),native.quat_mul(
        orientation([0.,y,0.]),orientation([p+alpha,0.,0.])))
    qu = native.quat_mul(ql,orientation(relative))
    _,_,spring,_ = native._joint_rotation(model(),ql,qu,ZERO,ZERO)
    m = frozen['upperMass']
    start = np.asarray(frozen['upperArm'])
    body = rx(-alpha-delta)@start + [bias*.001/m,0.,0.]
    arm = np.asarray(native.rotate(qu,tuple(body)))
    # Offset only the upper mass. The old aggregate centre already contains
    # its zero-bias contribution at the recorded relative pitch.
    adjusted = np.asarray(frozen['com'])+(R.T@arm-start)*(m/frozen['totalKg'])
    result = rigid.state(dict(frozen,com=adjusted),0.,q[:6])
    gravity = np.cross(arm,[0.,-m*frozen['gravity'],0.])
    result['residual'] += (gravity+spring).tolist()
    result.update(jointVectorRad=relative.tolist(),updatedUpperArmM=arm.tolist(),
                  updatedComM=result['centreArmM'],upperSpringNm=list(spring),
                  upperGravityNm=gravity.tolist())
    return result


def solve(frozen,bias):
    q = np.zeros(9)
    def error(p):
        return np.array(state(frozen,bias,p)['residual'])
    stop = None
    for n in range(11):
        now = state(frozen,bias,q)
        residual = np.asarray(now['residual'])
        J = np.column_stack([(error(q+e)-error(q-e))/(2*STEP) for e in STEP*np.eye(9)])
        sv = np.linalg.svd(J,compute_uv=False)
        rank = int(sum(sv>sv[0]*RCOND))
        if rank<9:
            stop = 'Rank deficient'
        elif max(abs(residual))<=TOL:
            if min(now['pullsN'])<=0:
                stop = 'Slack line'
            elif min(now['wallN'])<=0 or max(now['wallN'])>=frozen['wallCap']:
                stop = 'Changed wall regime'
            elif any(abs(a)>=limit for a,limit in zip(now['jointVectorRad'],
                     model().joint_limit_local_rad,strict=True)):
                stop = 'Exceeded original joint regime'
            break
        elif n==10:
            stop = 'Iteration limit'
        if stop:
            break
        step = np.linalg.solve(J,-residual)
        if max(abs(q+step))>.01:
            stop = 'Outside local search'
            break
        q += step
    centre = rigid.check_wall(frozen,dict(now,q=q[:6]))
    if stop is None and centre['usage']>=1:
        stop = 'Wall pressure centre outside model'
    return dict(momentKgMm=bias,q=q.tolist(),rank=rank,singular=sv.tolist(),
                updates=n,ok=stop is None,stop=stop,wallCentre=centre,**now)


def segment_check(frozen,case):
    """Resolve the internal force and form both net moments at the joint."""
    R = rigid.rotation(case['q'][3:6])
    joint = R@frozen['joint']
    upperKg = frozen['upperMass']
    lowerKg = frozen['totalKg']-upperKg
    g = np.array([0.,-frozen['gravity'],0.])
    onUpper = -upperKg*g
    leg = (np.asarray(frozen['com'])-frozen['joint'])*frozen['totalKg']
    leg -= upperKg*np.asarray(frozen['upperArm'])
    lowerArm = R@leg/lowerKg
    forces = np.vstack((case['linesN'],np.outer(case['wallN'],[0.,0.,-1.])))
    arms = np.vstack((frozen['eyes'],frozen['tips']))@R.T-joint
    torque = (np.cross(arms,forces).sum(axis=0)+np.cross(lowerArm,lowerKg*g)
              -case['upperSpringNm'])
    force = forces.sum(axis=0)+lowerKg*g-onUpper
    upperTorque = np.cross(case['updatedUpperArmM'],upperKg*g)+case['upperSpringNm']
    return dict(onUpperN=onUpper.tolist(),lowerForceN=force.tolist(),
                lowerMomentNm=torque.tolist(),upperMomentNm=upperTorque.tolist(),
                ok=bool(np.max(abs(np.r_[force,torque,upperTorque]))<=TOL))


def evaluate(old,top):
    frozen = geometry(old,top)
    cases = []
    for before in old['cases']:
        bias = before['momentKgMm']
        # Rechecking the old locked posture with a free joint must reveal
        # precisely the torque formerly supplied by the extra constraint.
        frozenPose = state(old['frozen'],bias,before['q']+[0.,0.,0.])
        expected = before['residual']+[-a for a in before['joint']['extraConstraintNm']]
        np.testing.assert_allclose(frozenPose['residual'],expected,atol=1.e-9,rtol=0)
        result = solve(frozen,bias)
        result['lockedResidual'] = frozenPose['residual']
        result['segments'] = segment_check(frozen,result)
        if result['ok'] and not result['segments']['ok']:
            result.update(ok=False,stop='Segment balance residual')
        cases.append(result)
    zero,pos,neg = cases
    parity = np.array([-1,1,1,1,-1,-1,1,-1,-1])
    center = float(max(abs(np.array(zero['q'])[parity<0])))
    match = float(max(abs(np.array(pos['q'])*parity-neg['q'])))
    ok = all(r['ok'] for r in cases) and max(center,match)<1.e-9
    return dict(shape=old['shape'],kg=old['kg'],dt=old['dt'],frozen=frozen,
                initial=state(frozen,0.,np.zeros(9)),cases=cases,controlsOk=ok,
                centeredMax=center,reflectedMax=match)


def sources():
    names = [rigid.OUTPUT,STATES,BODY,rigid.MOTION,'project/posture-path.json',
             'scripts/nine_flex_hold.py','scripts/nine_twist_hold.py',
             'simulation/src/odm_sim/stage08a_multibody_3d.py']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in names}


def report():
    pin = sources()
    archive = read(STATES)
    previous = read(rigid.OUTPUT)
    require(previous['sources']==rigid.sources() and
            all(archive['sources'][p]==pin[p] for p in (rigid.OUTPUT,rigid.MOTION)),
            'Changed rigid comparison')
    rows = []
    for old in previous['rows']:
        record, = [r for r in archive['rows'] if (r['kg'],r['dt'])==(old['kg'],old['dt'])]
        require(old['controlsOk'] and record['shape']==old['shape'] and
                all(record[k]==old['frozen'][k] for k in ('floorHash','rawHash')),
                'Unmatched controls')
        rows.append(evaluate(old,record['samples']['top']))
    require(len(rows)==4 and pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,localLimit=.01,tolerance=TOL,rankRatio=RCOND,
                differenceStep=STEP,scope='Static only. q starts with the 6 rigid corrections. '
                'The last 3 terms increment the rotation vector of the upper body in the lower frame. '
                'Residual ends with the upper moment about the joint in world axes.',
                jointStiffness=list(model().joint_stiffness_local_n_m_per_rad),
                jointLimitRad=list(model().joint_limit_local_rad),
                dynamicBalance=None,physicalFit=None,stability=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
