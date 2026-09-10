"""Explicit mass/inertia/joint tree for parameterized rigid body segments.

Absolute segment orientations and exact ball-joint positions. No anatomical
joint limits, muscle forces or tissue-pressure model is implied.
"""
from dataclasses import dataclass
import numpy as np
from experiments.variational_winding import rotation,skew


@dataclass(frozen=True)
class Segment:
    parent: int
    mass: float
    inertia: tuple
    parent_joint: tuple = (0.,0.,0.)
    child_joint: tuple = (0.,0.,0.)
    stiffness: float = 0.
    damping: float = 0.

    def __post_init__(self):
        if type(self.parent) is not int:raise ValueError('Integer parent index')
        for vector in (self.inertia,self.parent_joint,self.child_joint):
            if not isinstance(vector,tuple) or len(vector)!=3 or not np.all(np.isfinite(vector)):raise ValueError('Explicit finite segment vectors')
        if min(self.inertia)<=0 or 2*max(self.inertia)>sum(self.inertia):raise ValueError('Physical principal inertia')
        for value in (self.mass,self.stiffness,self.damping):
            if type(value) not in (int,float) or not np.isfinite(value) or value<0:raise ValueError('Finite nonnegative segment input')
        if self.mass==0:raise ValueError('Positive segment mass')


@dataclass(frozen=True)
class Model:
    segments: tuple
    gravity: tuple = (0.,-9.81,0.)

    def __post_init__(self):
        if not isinstance(self.segments,tuple) or not 1<=len(self.segments)<=16 or not all(isinstance(x,Segment) for x in self.segments):raise ValueError('One to sixteen explicit segments')
        for i,s in enumerate(self.segments):
            if (i==0 and s.parent!=-1) or (i>0 and not 0<=s.parent<i):raise ValueError('Rooted acyclic topological segment order')
        if self.segments[0].stiffness or self.segments[0].damping:raise ValueError('Root has no internal parent joint')
        if not isinstance(self.gravity,tuple) or len(self.gravity)!=3 or not np.all(np.isfinite(self.gravity)):raise ValueError('Finite gravity vector')

    @property
    def size(self):return 3+3*len(self.segments)


def validate(m,q,v=None):
    if np.shape(q)!=(m.size,) or not np.all(np.isfinite(q)):raise ValueError('Complete finite body coordinates')
    if any(np.linalg.norm(q[3+3*i:6+3*i])>=np.pi for i in range(len(m.segments))):raise ValueError('Segment rotation chart exceeded')
    if v is not None and (np.shape(v)!=(m.size,) or not np.all(np.isfinite(v))):raise ValueError('Complete finite body rates')


def frames(m,q):
    q=np.asarray(q)*1.;result=[]
    for i,segment in enumerate(m.segments):
        r,j=rotation(q[3+3*i:6+3*i]);omega=np.zeros((3,m.size),dtype=q.dtype);omega[:,3+3*i:6+3*i]=j
        if i==0:
            center=q[:3];velocity=np.zeros_like(omega);velocity[:,:3]=np.eye(3)
        else:
            pr,po,pc,pv=result[segment.parent];pa=pr@np.asarray(segment.parent_joint,dtype=q.dtype);ca=r@np.asarray(segment.child_joint,dtype=q.dtype)
            center=pc+pa-ca;velocity=pv-skew(pa)@po+skew(ca)@omega
        result.append((r,omega,center,velocity))
    return result


def point(m,q,index,local):
    if type(index) is not int or not 0<=index<len(m.segments) or np.shape(local)!=(3,) or not np.all(np.isfinite(local)):raise ValueError('Explicit segment and finite local point')
    r,o,c,v=frames(m,q)[index];arm=r@np.asarray(local)
    return c+arm,v-skew(arm)@o


def mass(m,q):
    q=np.asarray(q)*1.
    result=np.zeros((m.size,m.size),dtype=q.dtype)
    for s,(r,o,c,v) in zip(m.segments,frames(m,q)):result+=s.mass*v.T@v+o.T@(r@np.diag(np.asarray(s.inertia,dtype=q.dtype))@r.T)@o
    return result


def potential(m,q):
    f=frames(m,q);value=0.
    for i,s in enumerate(m.segments):
        r,o,c,v=f[i];value-=s.mass*np.asarray(m.gravity,dtype=np.asarray(q).dtype)@c
        if i:value+=.5*s.stiffness*(3-np.trace(f[s.parent][0].T@r))
    return value


def damping(m,q,v):
    f=frames(m,q);force=np.zeros(m.size);heat=0.
    for i,s in enumerate(m.segments):
        if i:
            mapping=f[i][1]-f[s.parent][1];relative=mapping@v;force-=s.damping*mapping.T@relative;heat+=s.damping*float(relative@relative)
    return force,heat


def evaluate(m,q,v,force=None):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);validate(m,q,v);matrix=mass(m,q);dm=np.empty((m.size,m.size,m.size));du=np.empty(m.size);eps=1e-25
    for i in range(m.size):
        z=q.astype(complex);z[i]+=eps*1j;dm[:,:,i]=mass(m,z).imag/eps;du[i]=potential(m,z).imag/eps
    mdot=np.einsum('ijk,k->ij',dm,v);gradient=.5*np.einsum('i,ijk,j->k',v,dm,v);f,heat=damping(m,q,v)
    if force is not None:
        force=np.asarray(force,dtype=float)
        if force.shape!=(m.size,) or not np.all(np.isfinite(force)):raise ValueError('Complete finite generalized force')
        f+=force
    acc=np.linalg.solve(matrix,f-du+gradient-mdot@v);canonical=matrix@v;angular=np.cross(q[:3],canonical[:3])
    for i in range(len(m.segments)):
        index=3+3*i;_,j=rotation(q[index:index+3]);angular+=np.linalg.solve(j.T,canonical[index:index+3])
    return dict(acceleration=acc,mass=matrix,energy=float(.5*v@matrix@v+potential(m,q)),heat_rate=heat,momentum=canonical[:3],angular_momentum=angular,power_balance=float(v@matrix@acc+.5*v@mdot@v+du@v+heat-(0. if force is None else v@force)))


def step(m,q,v,dt):
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite timestep')
    def rhs(y):
        row=evaluate(m,y[:m.size],y[m.size:2*m.size])
        return np.concatenate((y[m.size:2*m.size],row['acceleration'],(row['heat_rate'],)))
    y=np.concatenate((q,v,(0.,)));a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c);end=y+dt*(a+2*b+2*c+d)/6
    validate(m,end[:m.size],end[m.size:2*m.size]);return end[:m.size],end[m.size:2*m.size],float(end[-1])
