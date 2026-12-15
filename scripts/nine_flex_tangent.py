"""Virtual-work tangent about the suspended nine-coordinate static roots."""
from hashlib import sha256
import json
from math import sin, cos
import numpy as np
from scripts import nine_flex_hold as flex

ROOT,read,require = flex.ROOT,flex.read,flex.require
OUTPUT = 'project/nine-flex-tangent.json'
STEPS = (2.e-5,5.e-6,1.25e-6)
REFLECT = np.array([-1,1,1,1,-1,-1,1,-1,-1])


def work_matrix(frozen,q):
    """Map coordinate rates to velocity at eyes and world angular rates.

    The last triple gives upper angular velocity minus lower angular velocity.
    """
    _,y,r = q[3:6]
    v = np.asarray(q[6:])+[frozen['jointDeltaRad'],0.,0.]
    a,b,c = v
    K = np.array([[0.,-c,b],[c,0.,-a],[-b,a,0.]])
    t = np.linalg.norm(v)
    A,B = ((.5-t*t/24,1/6-t*t/120) if t<1.e-4 else
           ((1-cos(t))/t**2,(t-sin(t))/t**3))
    J = np.eye(3)+A*K+B*(K@K)
    R = flex.rigid.rotation(q[3:6])@flex.rx(frozen['lowerRad'])
    W = np.eye(9)
    W[3:6,3:6] = [[cos(r)*cos(y),-sin(r),0.],
                  [sin(r)*cos(y),cos(r),0.],[-sin(y),0.,1.]]
    W[6:,6:] = R@J
    return W


def sample(f,bias,q):
    state = flex.state(f,bias,q)
    pulls = np.asarray(state['pullsN'])
    wall = np.asarray(state['wallN'])
    joint = np.asarray(state['jointVectorRad'])
    margin = np.asarray(flex.model().joint_limit_local_rad)-abs(joint)
    require(min(pulls)>0 and min(wall)>0 and max(wall)<f['wallCap'] and min(margin)>0,
            'Perturbation changed line, wall or joint regime')
    usage = flex.rigid.check_wall(f,dict(state,q=q[:6]))['usage']
    require(usage<1.,'Wall pressure centre left model')
    force = work_matrix(f,q).T@state['residual']
    # Stored energy at fixed paid lengths within this contact regime.
    spring = np.asarray(flex.model().joint_stiffness_local_n_m_per_rad)
    energy = (.5*(pulls@pulls/f['lineK']+wall@wall/f['wallK']+spring@joint**2)
              +f['totalKg']*f['gravity']*(q[1]+state['updatedComM'][1]))
    return force,energy,[min(pulls),min(wall),f['wallCap']-max(wall),min(margin),1-usage]


def probe(frozen,case):
    q = np.asarray(case['q'])
    bias = case['momentKgMm']
    force,U,initial = sample(frozen,bias,q)
    require(np.max(abs(force))<2*flex.TOL,'Input is not a virtual-work root')
    margins = [initial]
    def test(p):
        F,E,room = sample(frozen,bias,p)
        margins.append(room)
        return F,E
    checks = []
    for h in STEPS:
        K = np.column_stack([(test(q-e)[0]-test(q+e)[0])/(2*h) for e in h*np.eye(9)])
        symmetric = (K+K.T)/2
        values,vectors = np.linalg.eigh(symmetric)
        # The other eight generalized forces stay zero. Use the raw
        # tangent here so that any asymmetric coupling remains visible.
        direction = np.linalg.solve(K,np.eye(9)[6])
        relaxed = 1/direction[6]
        require(np.linalg.norm(K@(direction*relaxed)-np.eye(9)[6]*relaxed)<1.e-7,
                'Unresolved pitch projection')
        checks.append(dict(h=h,tangent=K.tolist(),symmetricEigenvalues=values.tolist(),
                           relaxedJointXNmPerRad=float(relaxed),
                           skewNorm=float(np.linalg.norm((K-K.T)/2,2))))
    direction = vectors[:,0]
    if direction[np.argmax(abs(direction))]<0:
        direction = -direction
    # A larger centered stencil protects this independent energy curvature
    # from subtractive cancellation. Check the contact regime here too.
    energy = []
    for h in (2.e-4,1.e-4):
        F1,U1 = test(q+h*direction)
        F2,U2 = test(q-h*direction)
        value = ((U1-U)+(U2-U))/h**2
        energy.append(dict(h=h,curvature=float(value),restoringPlus=float((force-F1)@direction/h),
                           restoringMinus=float((F2-force)@direction/h)))
    change = max(float(np.linalg.norm(K-s['tangent'],2)) for s in checks[:-1])
    discrepancy = max(abs(x['curvature']-values[0]) for x in energy)
    noise = max(change,discrepancy,max(c['skewNorm'] for c in checks))
    sign = 'positive' if values[0]>10*noise else 'negative' if values[0]<-10*noise else 'unclear'
    return dict(momentKgMm=bias,checks=checks,minMargins=np.min(margins,axis=0).tolist(),
                finestMin=float(values[0]),maxStepChange=change,energyCheck=energy,
                weakestDirection=direction.tolist(),
                maxEnergyDifference=float(discrepancy),minimumSign=sign)


def evaluate(archive):
    rows = []
    for row in archive['rows']:
        require(row['controlsOk'] and all(v['ok'] and v['segments']['ok'] for v in row['cases']),
                'Reassess if the accepted controls change')
        cases = [probe(row['frozen'],v) for v in row['cases']]
        zero,pos,neg = cases
        require(zero['momentKgMm']==0 and pos['momentKgMm']==-neg['momentKgMm']>0,
                'Expected centered and mirrored cases')
        def mismatch(l,r):
            return max(float(np.linalg.norm(REFLECT[:,None]*a['tangent']*REFLECT-b['tangent'],2))
                       for a,b in zip(l['checks'],r['checks'],strict=True))
        rows.append(dict(kg=row['kg'],shape=row['shape'],dt=row['dt'],cases=cases,
                         mirrorDifference=mismatch(pos,neg),centerDifference=mismatch(zero,zero)))
    require(len(rows)==4,'Missing endpoint or integration step')
    return dict(rows=rows,steps=list(STEPS),scope='Suspended static comparison at 12 s only. '
                'Raw tangent of negative generalized forces in coordinates scaled by 1 m and 1 rad. '
                'Margins are line N, wall N, wall cap spare N, joint rad and wall usage spare.',
                stability=None,dynamicBalance=None,physicalFit=None)


def sources():
    paths = (flex.OUTPUT,'scripts/nine_flex_tangent.py',
             'simulation/scenarios/integration_i2_supported_transition_3d.json')
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def report():
    pin = sources()
    archive = read(flex.OUTPUT)
    require(archive['sources']==flex.sources(),'Changed hold inputs')
    result = evaluate(archive)
    require(sources()==pin,'Changed source files')
    return dict(sources=pin,**result)


if __name__=='__main__':
    result = report()
    with (ROOT/OUTPUT).open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,allow_nan=False,indent=2)
        out.write('\n')
