"""Compiled evaluation of the unchanged articulated reference equations."""
from collections import namedtuple
import numpy as np
from numba import njit
from numba.extending import register_jitable
from scripts import articulated_body as reference

Segment=namedtuple('Segment',tuple(reference.Segment.__dataclass_fields__))
Model=namedtuple('Model',('segments','gravity','size'))
for name in ('rotation','skew','frames','mass','potential','damping'):
    register_jitable(getattr(reference,name))


def parameters(m):
    return Model(tuple(Segment(s.parent,float(s.mass),tuple(map(float,s.inertia)),tuple(map(float,s.parent_joint)),tuple(map(float,s.child_joint)),float(s.stiffness),float(s.damping)) for s in m.segments),tuple(map(float,m.gravity)),m.size)


@njit(cache=False)
def raw(m,q,v,force):
    matrix=reference.mass(m,q);gradient=np.zeros(m.size);du=np.zeros(m.size);eps=1e-25;vc=v.astype(np.complex128)
    for i in range(m.size):
        z=q.astype(np.complex128);z[i]+=eps*1j
        gradient[i]=(.5*vc@reference.mass(m,z)@vc).imag/eps;du[i]=reference.potential(m,z).imag/eps
    mdot_v=(reference.mass(m,q.astype(np.complex128)+1j*eps*vc)@vc).imag/eps
    damping,heat=reference.damping(m,q,v);acc=np.linalg.solve(matrix,force+damping-du+gradient-mdot_v)
    energy=.5*v@matrix@v+reference.potential(m,q)
    balance=v@(matrix@acc)+.5*v@mdot_v+du@v+heat-v@force
    return acc,matrix,heat,energy,balance


def evaluate(m,q,v,force=None):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);reference.validate(m,q,v);f=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    if f.shape!=(m.size,) or not np.all(np.isfinite(f)):raise ValueError('Complete finite force')
    acc,matrix,heat,energy,balance=raw(parameters(m),q,v,f);canonical=matrix@v;angular=np.cross(q[:3],canonical[:3])
    for i in range(len(m.segments)):
        k=3+3*i;_,j=reference.rotation(q[k:k+3]);angular+=np.linalg.solve(j.T,canonical[k:k+3])
    return dict(acceleration=acc,mass=matrix,heat_rate=float(heat),energy=float(energy),momentum=canonical[:3],angular_momentum=angular,power_balance=float(balance))
