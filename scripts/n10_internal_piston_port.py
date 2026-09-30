"""Owned internal-mass correction for the existing generalized body mechanics.

The baseline inventory ALREADY includes each piston frozen at its mounting
point. Subtract that point contribution and add its actual moving contribution.
Piston coordinates stay in the actuator state, not duplicated in cable q.
This port is prepared for integration; existing runtime guards still apply.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_winding as w


@dataclass(frozen=True)
class Pistons:
    masses:tuple
    offsets:tuple
    axes:tuple

    def __post_init__(self):
        n=len(self.masses)
        if not 1<=n<=4 or any(not isinstance(x,tuple) for x in (self.masses,self.offsets,self.axes)) or len(self.offsets)!=n or len(self.axes)!=n:raise ValueError('Explicit matched owned piston arrays required')
        if any(type(m) not in (int,float) or not np.isfinite(m) or m<=0 for m in self.masses):raise ValueError('Positive piston masses required')
        a=np.asarray(self.offsets);b=np.asarray(self.axes)
        if a.shape!=(n,3) or b.shape!=(n,3) or not np.all(np.isfinite(np.r_[a.ravel(),b.ravel()])) or max(abs(np.linalg.norm(b,axis=1)-1))>1e-12:raise ValueError('Finite offsets and unit piston axes required')


def residual_inventory(p,dry_mass,dry_inertia):
    remaining=dry_mass-sum(p.masses)
    if remaining<=0:raise ValueError('Moving pistons must be an inventoried subset')
    first=sum((m*np.array(a) for m,a in zip(p.masses,p.offsets)),start=np.zeros(3));com=-first/remaining
    tensor=np.array(dry_inertia,dtype=float,copy=True)
    for m,a in zip(p.masses,p.offsets):
        a=np.array(a);tensor-=m*((a@a)*np.eye(3)-np.outer(a,a))
    tensor-=remaining*((com@com)*np.eye(3)-np.outer(com,com));eigen=np.linalg.eigvalsh(tensor)
    if np.max(abs(tensor-tensor.T))>1e-12 or eigen[0]<=0 or eigen[-1]>sum(eigen[:2])+1e-12:raise ValueError('Piston removal leaves an unrealizable residual housing')
    return remaining,com,tensor


def delta_mass(p,phi,x):
    phi=np.asarray(phi)*1.;x=np.asarray(x);R,J=w.rotation(phi);n=len(p.masses);out=np.zeros((6+n,6+n),dtype=np.result_type(phi,x,float))
    for i,(mass,offset,axis) in enumerate(zip(p.masses,p.offsets,p.axes)):
        offset=np.asarray(offset);axis=np.asarray(axis);frozen=np.zeros((3,6+n),dtype=out.dtype);frozen[:,:3]=np.eye(3);frozen[:,3:6]=-w.skew(R@offset)@J
        moving=frozen.copy();moving[:,3:6]=-w.skew(R@(offset+axis*x[i]))@J;moving[:,6+i]=R@axis
        out+=mass*(moving.T@moving-frozen.T@frozen)
    return out


def delta_potential(p,phi,x,gravity):
    R,_=w.rotation(phi);return -np.asarray(gravity)@sum((mass*(R@np.asarray(axis))*value for mass,axis,value in zip(p.masses,p.axes,x)),start=np.zeros(3,dtype=np.result_type(phi,x,float)))


def correction(p,phi,velocity,x,piston_velocity,gravity):
    phi=np.asarray(phi);x=np.asarray(x);velocity=np.asarray(velocity);pv=np.asarray(piston_velocity);n=len(p.masses)
    if phi.shape!=(3,) or velocity.shape!=(6,) or x.shape!=(n,) or pv.shape!=(n,) or not np.all(np.isfinite(np.r_[phi,velocity,x,pv,gravity])):raise ValueError('Finite complete generalized piston state required')
    z=np.r_[np.zeros(3),phi,x];v=np.r_[velocity,pv];M=delta_mass(p,phi,x);eps=1e-25;grad=np.zeros(6+n);du=np.zeros(6+n)
    for j in range(3,6+n):
        zz=z.astype(complex);zz[j]+=1j*eps;dm=delta_mass(p,zz[3:6],zz[6:]).imag/eps;grad[j]=.5*v@dm@v
        du[j]=delta_potential(p,zz[3:6],zz[6:],gravity).imag/eps
    zz=z.astype(complex)+1j*eps*v;mdot=delta_mass(p,zz[3:6],zz[6:]).imag/eps
    return M,grad-mdot@v-du,float(.5*v@M@v),float(delta_potential(p,phi,x,gravity))


def augment(p,base_mass,base_load,q,v,x,piston_velocity,internal_forces,gravity):
    q=np.asarray(q);v=np.asarray(v);M=np.asarray(base_mass);load=np.asarray(base_load);n=len(q);k=len(p.masses)
    if M.shape!=(n,n) or load.shape!=(n,) or v.shape!=(n,) or n<6 or np.shape(internal_forces)!=(k,):raise ValueError('Matching base dynamics and independent internal forces required')
    dM,dF,dK,dU=correction(p,q[3:6],v[:6],x,piston_velocity,gravity);full=np.zeros((n+k,n+k));full[:n,:n]=M;F=np.r_[load,internal_forces];indices=np.r_[np.arange(6),np.arange(n,n+k)]
    full[np.ix_(indices,indices)]+=dM;F[indices]+=dF
    return full,F,dict(kinetic_correction_J=dK,potential_correction_J=dU)
