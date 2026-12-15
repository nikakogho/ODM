"""Undamped fixed-payout normal modes at the 12-second flexed static roots."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import nine_flex_tangent as tangent, nine_region_tensor as tensors

flex = tangent.flex
ROOT,read,require = flex.ROOT,flex.read,flex.require
OUTPUT = 'project/nine-hold-modes.json'
MOTION = 'project/nine-region-motion.json'
REFLECT = tangent.REFLECT
RCOND = 1.e-10


def skew(v):
    x,y,z = v
    return np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])


def kinematics(frozen,case,body):
    """Map qdot to both centre velocities and local angular velocities."""
    q = np.asarray(case['q'])
    W = tangent.work_matrix(frozen,q)
    eye,lower,relative = W[:3],W[3:6],W[6:]
    upper = lower+relative
    R = flex.rigid.rotation(q[3:6])
    L = R@flex.rx(frozen['lowerRad'])
    U = L@np.asarray(flex.native.quat_matrix(flex.orientation(case['jointVectorRad'])))
    joint = R@frozen['joint']
    arm = U@(np.asarray(body['upperCentre'])+[case['momentKgMm']*.001/body['upperKg'],0.,0.])
    np.testing.assert_allclose(arm,case['updatedUpperArmM'],atol=1.e-10,rtol=0)
    # Both segments share a single joint velocity. Lower centre is
    # opposite its stored centre-to-joint vector. Upper arm points out.
    V = eye-skew(joint)@lower
    vl = V+skew(L@body['lowerCentre'])@lower
    vu = V-skew(arm)@upper
    return vl,L.T@lower,vu,U.T@upper


def mass(frozen,case,body,lower_tensor):
    vl,wl,vu,wu = kinematics(frozen,case,body)
    return (body['lowerKg']*(vl.T@vl)+wl.T@lower_tensor@wl
            +body['upperKg']*(vu.T@vu)+wu.T@np.diag(body['upperInertia'])@wu)


def eigen(M,K):
    """Symmetric generalized eigenproblem. Columns normalized in the mass metric."""
    L = np.linalg.cholesky(M)
    A = np.linalg.solve(L,K)
    B = np.linalg.solve(L,A.T).T
    values,v = np.linalg.eigh(.5*(B+B.T))
    modes = np.linalg.solve(L.T,v)
    for x in modes.T:
        if x[np.argmax(abs(x))]<0:
            x *= -1
    np.testing.assert_allclose(modes.T@M@modes,np.eye(9),atol=1.e-10,rtol=0)
    error = np.linalg.norm(K@modes-(M@modes)*values,axis=0)
    require(max(error)<1.e-6,'Unresolved eigenpair')
    return values,modes,error


def frequencies(values):
    # A negative or neutral direction must not become a positive frequency.
    return [float(np.sqrt(v)/(2*np.pi)) if v>0 else None for v in values]


def compare(frozen,case,body,sample,tensor):
    require(case['ok'] and case['segments']['ok'] and case['momentKgMm']==sample['momentKgMm'],
            'Different static root')
    require(sample['minimumSign']=='positive','Reassess non-restoring tangent')
    matrices = [np.diag(body['lowerInertia']),tensor['localKgM2'],tensor['from50KgM2']]
    masses = [mass(frozen,case,body,inertia) for inertia in matrices]
    M = masses[0]
    np.testing.assert_allclose(M[:3,:3],np.eye(3)*body['totalKg'],rtol=0,atol=1.e-10)
    np.testing.assert_allclose(M,M.T,rtol=0,atol=1.e-10)
    mv = np.linalg.eigvalsh(M)
    rank = int(sum(mv>mv[-1]*RCOND))
    require(rank==9,'Degenerate kinetic energy')
    steps = [np.array(item['tangent']) for item in sample['checks']]
    K = .5*(steps[-1]+steps[-1].T)
    values,modes,error = eigen(M,K)
    require(min(values)>0,'Unexpected nonpositive mode')
    hz = np.array(frequencies(values))
    def series(m,k):
        return np.array(frequencies(eigen(m,k)[0]))
    alternatives = [series(m,K) for m in masses[1:]]
    variation = [float(max(abs(series(M,.5*(k+k.T))-hz))) for k in steps[:-1]]
    return dict(momentKgMm=case['momentKgMm'],mass=M.tolist(),rank=rank,
                condition=float(mv[-1]/mv[0]),massEigenvalues=mv.tolist(),
                lambdaPerS2=values.tolist(),hz=hz.tolist(),modes=modes.tolist(),
                residualNorm=error.tolist(),stepsPerFastest=float(1/(frozen['dt']*hz[-1])),
                maxOmegaDt=float(frozen['dt']*np.sqrt(values[-1])),
                localTensorHz=alternatives[0].tolist(),from50TensorHz=alternatives[1].tolist(),
                maxChangeTensorHz=max(float(max(abs(h-hz))) for h in alternatives),
                maxStencilChangeHz=max(variation))


def sources():
    paths = [tangent.OUTPUT,flex.OUTPUT,tensors.OUTPUT,MOTION,'scripts/nine_hold_modes.py',
             'scripts/nine_flex_tangent.py','scripts/nine_flex_hold.py','scripts/nine_region_tensor.py']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def report():
    pin = sources()
    for module in (tangent,flex,tensors):
        require(read(module.OUTPUT)['sources']==module.sources(),'Changed input '+module.OUTPUT)
    rows = []
    for row in read(flex.OUTPUT)['rows']:
        def match(path):
            selected, = [r for r in read(path)['rows'] if r['kg']==row['kg'] and r['dt']==row['dt']
                         and r['shape']==row['shape'] and r.get('cellsPerSide',881)==881]
            return selected
        t = match(tangent.OUTPUT)
        motion = match(MOTION)['trial']
        b = motion['body']
        tensor = match(tensors.OUTPUT)
        require(motion['rawHash']==row['frozen']['rawHash'] and row['controlsOk'],'Different body')
        np.testing.assert_allclose(tensor['nativeKgM2'],b['lowerInertia'],rtol=0,atol=1.e-10)
        np.testing.assert_allclose(tensor['lowerLocalM'],-np.array(b['lowerCentre']),rtol=0,atol=1.e-10)
        cases = [compare(row['frozen'],c,b,s,tensor)
                 for c,s in zip(row['cases'],t['cases'],strict=True)]
        zero,pos,neg = cases
        # At a centred root, the reflection-odd sector contains lateral
        # translation, yaw and roll of both bodies. Across a bias the
        # sectors mix, so only label the exactly centred reference.
        basis = np.asarray(zero['modes'])
        metric = np.asarray(zero['mass'])
        signs = np.sign(np.diag(basis.T@metric@(REFLECT[:,None]*basis)))
        require(sum(signs<0)==5 and np.max(abs(REFLECT[:,None]*basis-basis*signs))<1.e-7,
                'Unresolved reflection sectors')
        for sample in cases:
            v = np.asarray(sample['modes'])
            agreement = np.diag(basis.T@metric@v)**2/np.diag(v.T@metric@v)
            sample['centeredOverlapSquared'] = agreement.tolist()
        for a,bias in [(zero,zero),(pos,neg)]:
            np.testing.assert_allclose(REFLECT[:,None]*a['mass']*REFLECT,bias['mass'],rtol=0,atol=1.e-9)
            np.testing.assert_allclose(a['hz'],bias['hz'],rtol=0,atol=1.e-6)
        rows.append(dict(shape=row['shape'],kg=row['kg'],dt=row['dt'],cases=cases,
                         centeredParity=signs.astype(int).tolist()))
    require(len(rows)==4 and pin==sources(),'Incomplete or changed inputs')
    return dict(sources=pin,rows=rows,rankRatio=RCOND,steps=list(tangent.STEPS),
                scope='Undamped small oscillations at the suspended equilibrium only. Native '
                'diagonal local inertias about segment centres. Mode vectors are mass-normalized '
                'columns in the original nine coordinates. Both alternate tensors change only '
                'the lower inertia. No controller, contact changes or motion integration.',
                stability=None,dynamicBalance=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,indent=2)
        stream.write('\n')
