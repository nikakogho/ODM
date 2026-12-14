"""Local pitch-plane potential curvature at verified static side equilibria."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np

from scripts import posture_side as side

pb,m,V = side.pb,side.m,side.V
ROOT = m.ROOT
SOURCE = 'project/posture-side.json'


def hashes():
    return {**side.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (SOURCE,'scripts/posture_stiffness.py')}}


def point(vector,a):
    return np.array([pb.y(vector,a),pb.z(vector,a)])


def evaluate(row,cargo,q):
    """Return potential and its exact gradient and Hessian in y,z,lower,upper."""
    f = pb.frame(row)
    lower,upper = q[2:]
    h = f.kg*.45*row['gravity']/f.weight
    load = f.weight
    # Upper person centre rotates with the torso. Cargo moves with the pelvis.
    c = f.upper*point(f.joint,lower)+(f.upper-h)*point(cargo,lower)
    u = h*point(f.original,upper)
    energy = load*(q[0]+c[0]+u[0])
    grad = load*np.array([1.,0.,-c[1],-u[1]])
    hess = load*np.diag([0.,0.,-c[0],-u[0]])
    spring,limit,_ = f.jointLaw
    if abs(upper-lower)>=limit:
        raise ValueError('Soft limit outside this branch')
    d = np.array([0.,0.,-1.,1.])
    energy += .5*spring*(upper-lower)**2
    grad += spring*(upper-lower)*d
    hess += spring*np.outer(d,d)
    eye = point(f.eye,lower)
    delta = np.array(f.end[1:])-q[:2]-eye
    chord = np.hypot(f.end[0]-f.eye[0],np.linalg.norm(delta))
    if chord<=f.rest:
        raise ValueError('Slack')
    J = np.array([[-1.,0.,eye[1],0.],[0.,-1.,-eye[0],0.]])
    slope = delta@J/chord
    curvature = (J.T@J-np.outer(slope,slope))/chord
    curvature[2,2] += delta@eye/chord
    # Two stretched lines with the same extension.
    energy += f.k*(chord-f.rest)**2
    grad += 2*f.k*(chord-f.rest)*slope
    hess += 2*f.k*(np.outer(slope,slope)+(chord-f.rest)*curvature)
    k = f.law.wall_stiffness_n_per_m/2
    for tip in row['tips']:
        pos = point(tip,lower)
        depth = q[1]+pos[1]-f.law.wall_plane_z_m
        if not 0<k*depth<f.law.wall_capacity_n/2:
            raise ValueError('Contact branch changed')
        slope = np.array([0.,1.,pos[0],0.])
        energy += .5*k*depth**2
        grad += k*depth*slope
        hess += k*np.outer(slope,slope)
        hess[2,2] -= k*depth*pos[1]
    return energy,grad,hess


def check(row,cargo,case):
    q = np.array([*case['pl'][1:],case['lower'],case['upper']])
    _,grad,hess = evaluate(row,cargo,q)
    step = 1e-5
    approx = np.column_stack([(evaluate(row,cargo,q+v)[1]-evaluate(row,cargo,q-v)[1])/(2*step)
                               for v in np.eye(4)*step])
    error = float(np.max(np.abs(approx-hess)))
    if not case['balanced'] or np.max(np.abs(grad))>1e-7 or error>.001:
        raise ValueError('Check equilibrium or derivatives')
    # Remove translations by minimising the local quadratic in y and z.
    translational = hess[:2,:2]
    reduced = hess[2:,2:]-hess[2:,:2]@np.linalg.solve(translational,hess[:2,2:])
    angles = np.linalg.eigvalsh(reduced)
    return dict(kg=case['kg'],profile=case['profile'],origin=case['origin'],
                maxGradient=float(np.max(np.abs(grad))),difference=error,
                translationMin=float(np.linalg.eigvalsh(translational)[0]),
                pitchMin=float(angles[0]),positive=bool(np.min(np.linalg.eigvalsh(hess))>0))


def report():
    before = hashes()
    data = m.read(SOURCE)
    if data['sources']!=side.hashes():
        raise ValueError('Changed geometry')
    controls = {v['kg']:v for v in pb.references()}
    drawings = {v['id']:v for v in data['drawings']}
    rows = [check(controls[r['kg']],V.scale(drawings[r['profile']][r['origin']],.001),r) for r in data['cases']]
    if before!=hashes():
        raise ValueError('Sources changed')
    return dict(sources=before,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
