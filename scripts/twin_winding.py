"""Mechanical two-line assembly proof; no shared electrical runtime yet.

Each local mass contains half of the common dry bodies as an assembly device.
Those fractions are never treated as separate physical bodies. Both local
coordinate maps point to the SAME global body coordinates and rates.
"""
from dataclasses import dataclass,replace
from functools import lru_cache
import numpy as np
from experiments import variational_winding as w


@dataclass(frozen=True)
class Model:
    mechanical: w.Model
    outlets: tuple = ((0.,.2,.1),(0.,-.2,-.1))
    line_models: tuple | None = None

    def __post_init__(self):
        if not isinstance(self.mechanical,w.Model):raise ValueError('Explicit mechanical model required')
        if self.mechanical.lower_mass:raise ValueError('This assembly does not include an extra ideal lower joint')
        if not isinstance(self.outlets,tuple) or len(self.outlets)!=2 or any(not isinstance(x,tuple) or len(x)!=3 or not np.all(np.isfinite(x)) for x in self.outlets):raise ValueError('Two finite outlets required')
        if self.line_models is not None:
            if not isinstance(self.line_models,tuple) or len(self.line_models)!=2 or not all(isinstance(m,w.Model) for m in self.line_models):raise ValueError('Two explicit complete line models')
            shared=('dry_mass','dry_inertia','gravity','lower_mass','lower_inertia','upper_joint','lower_joint','joint_stiffness','person_mass','person_inertia','person_position')
            if any(getattr(m,key)!=getattr(self.mechanical,key) for m in self.line_models for key in shared):raise ValueError('Line models must share exactly one body specification')

    @property
    def size(self):return self.common_size+sum(3*(self.mechanical if self.line_models is None else self.line_models[i]).cells+3 for i in (0,1))

    @property
    def common_size(self):return 12 if self.mechanical.person_mass else 6

    @lru_cache(maxsize=256)
    def component(self,index):
        if index not in (0,1):raise ValueError('Two line indices')
        m=self.mechanical if self.line_models is None else self.line_models[index]
        return replace(m,dry_mass=m.dry_mass/2,dry_inertia=tuple(x/2 for x in m.dry_inertia),person_mass=m.person_mass/2,person_inertia=tuple(x/2 for x in m.person_inertia),outlet=self.outlets[index])

    def indices(self,index):
        if index not in (0,1):raise ValueError('Two line indices')
        n=self.component(index).cells;start=self.common_size+sum(3*self.component(i).cells+3 for i in range(index))
        return np.array([*range(6),*range(start,start+1+3*n),*range(6,self.common_size),start+1+3*n,start+2+3*n])


def initial(m,length=1.,stretch=1.):
    q=np.zeros(m.size);v=np.zeros(m.size)
    for i in (0,1):
        local_q,local_v=w.initial(m.component(i),length=length,stretch=stretch);index=m.indices(i);q[index]=local_q;v[index]=local_v
    return q,v


def mass(m,q):
    result=np.zeros((m.size,m.size),dtype=q.dtype)
    for i in (0,1):
        index=m.indices(i);result[np.ix_(index,index)]+=w.mass(m.component(i),q[index])
    return result


def potential(m,q):return sum(w.potential(m.component(i),q[m.indices(i)]) for i in (0,1))


def evaluate(m,q,v,force=None):
    force=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    if force.shape!=(m.size,) or not np.all(np.isfinite(force)):raise ValueError('Complete finite generalized force required')
    matrix=np.zeros((m.size,m.size));rhs=force.copy();momentum=np.zeros(3);angular=np.zeros(3)
    for i in (0,1):
        index=m.indices(i);row=w.evaluate(m.component(i),q[index],v[index])
        matrix[np.ix_(index,index)]+=row['mass'];rhs[index]+=row['mass']@row['acceleration'];momentum+=row['momentum'];angular+=row['angular_momentum']
    return dict(acceleration=np.linalg.solve(matrix,rhs),mass=matrix,energy=float(.5*v@matrix@v+potential(m,q)),momentum=momentum,angular_momentum=angular)


def oracle(m,q,v,force):
    eps=1e-25;dm=np.empty((m.size,m.size,m.size));du=np.empty(m.size)
    for i in range(m.size):
        z=q.astype(complex);z[i]+=eps*1j;dm[:,:,i]=mass(m,z).imag/eps;du[i]=potential(m,z).imag/eps
    mdot=np.einsum('ijk,k->ij',dm,v);grad=.5*np.einsum('i,ijk,j->k',v,dm,v)
    return np.linalg.solve(mass(m,q),force-du+grad-mdot@v)


def step(m,q,v,dt,force=None):
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite timestep')
    force=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    for i in (0,1):
        index=m.indices(i);local=m.component(i);w.validate(local,q[index],v[index])
        if dt>.05*q[index[6]]/local.cells/(np.sqrt(local.ea/local.density)+abs(v[index[6]])):raise ValueError('Unresolved twin step')
    def rhs(y):
        q=y[:m.size];v=y[m.size:2*m.size]
        return np.concatenate((v,evaluate(m,q,v,force)['acceleration'],(float(force@v),)))
    y=np.concatenate((q,v,(0.,)));a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c);end=y+dt*(a+2*b+2*c+d)/6
    return end[:m.size],end[m.size:2*m.size],float(end[-1])
