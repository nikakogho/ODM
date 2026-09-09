"""Stateless fixed-macro-interval Radau reference, not accepted runtime."""
from dataclasses import dataclass
import time
import numpy as np
from scipy import sparse
from scipy.integrate import solve_ivp
from simulation.scripts import r13_penalty_jacobian_probe as g
from simulation.scripts import r13_continuous_rotor_contact as friction


@dataclass(frozen=True)
class AbsoluteTolerances:
    """Dimensioned local error scales; not bounds on global physical error."""
    position_m: float
    velocity_m_s: float
    angle_rad: float
    spin_rad_s: float
    energy_J: float

    def __post_init__(self):
        for value in self.__dict__.values():
            if isinstance(value,bool) or not np.isscalar(value) or not np.isfinite(value) or value<=0:
                raise ValueError('Absolute tolerances must be positive finite scalars')

    @classmethod
    def legacy(cls,rtol):
        return cls(rtol*1e-3,rtol,rtol*1e-3,rtol,rtol*1e-3)

    def vector(self,n):
        return np.r_[np.full(n,self.position_m),np.full(n,self.velocity_m_s),
                     self.angle_rad,self.spin_rad_s,self.energy_J,self.energy_J]


def matrix(band):
    size=band.shape[1]; rr=[]; cc=[]; data=[]
    for offset in range(-5,6):
        col=np.arange(max(0,-offset),min(size,size-offset)); rr.extend(col+offset); cc.extend(col); data.extend(band[5+offset,col])
    result=sparse.csc_matrix((data,(rr,cc)),shape=(size,size)); result.eliminate_zeros(); return result


@dataclass
class Model:
    rest: np.ndarray
    mass: np.ndarray
    inertia: float=.002
    ea: float=2.5e6
    stiffness: float=1e9
    radius: float=.0325
    mu: float=.2
    epsilon: float=1e-6
    pinned: tuple=()
    external_forces: np.ndarray | None=None

    def __post_init__(self):
        self.rest=np.array(self.rest,dtype=float,copy=True); self.mass=np.array(self.mass,dtype=float,copy=True)
        if self.mass.ndim!=1 or self.rest.shape!=(len(self.mass)-1,) or np.any(~np.isfinite(self.mass)) or np.any(~np.isfinite(self.rest)) or np.any(self.mass<=0) or np.any(self.rest<=0): raise ValueError('positive finite material arrays required')
        if any(not np.isfinite(v) or v<=0 for v in (self.inertia,self.ea,self.stiffness,self.radius,self.epsilon)) or not np.isfinite(self.mu) or self.mu<0: raise ValueError('invalid material/contact parameters')
        if any(isinstance(i,bool) or not isinstance(i,int) or i<0 or i>=len(self.mass) for i in self.pinned): raise ValueError('invalid pinned nodes')
        self.rest.flags.writeable=False; self.mass.flags.writeable=False
        forces=np.zeros((len(self.mass),3)) if self.external_forces is None else np.array(self.external_forces,dtype=float,copy=True)
        if forces.shape!=(len(self.mass),3) or np.any(~np.isfinite(forces)): raise ValueError('Expected finite constant world forces per node')
        forces.flags.writeable=False; self.external_forces=forces

    def unpack(self,y):
        n=3*len(self.mass)
        return y[:n].reshape(-1,3),y[n:2*n].reshape(-1,3),y[2*n+1]

    def initial_force_residual(self,x):
        force=g.evaluate(x,self.rest,self.ea,self.stiffness,self.radius)[0]+self.external_forces
        free=[i for i in range(len(self.mass)) if i not in self.pinned]
        return float(np.max(abs(force[free]))) if free else 0.

    def rhs(self,time,y,torque):
        x,v,omega=self.unpack(y); n=x.size
        f=g.evaluate(x,self.rest,self.ea,self.stiffness,self.radius)[0]
        contact=friction.values(x,v,omega,self.rest,self.stiffness,self.radius,self.mu,self.epsilon)
        derivative=np.r_[v.ravel(),((f+contact[0]+self.external_forces)/self.mass[:,None]).ravel(),omega,(torque(time)+contact[1])/self.inertia,contact[2],torque(time)*omega]
        for node in self.pinned:
            derivative[3*node:3*node+3]=0.; derivative[n+3*node:n+3*node+3]=0.
        return derivative

    def jac(self,time,y,torque):
        from simulation.scripts.r13_radau_sparse import assemble
        x,v,omega=self.unpack(y)
        c=friction.evaluate(x,v,omega,self.rest,self.stiffness,self.radius,self.mu,self.epsilon)
        return assemble(g.conservative(x,self.rest,self.ea,self.stiffness,self.radius),c,self.mass,self.inertia,torque(time),self.pinned)

    def jac_reference(self,time,y,torque):
        x,v,omega=self.unpack(y); n=x.size
        c=friction.evaluate(x,v,omega,self.rest,self.stiffness,self.radius,self.mu,self.epsilon)
        inverse=sparse.diags(np.repeat(1/self.mass,3)); J=sparse.lil_matrix((2*n+4,2*n+4))
        J[:n,n:2*n]=sparse.eye(n)
        J[n:2*n,:n]=inverse@matrix(g.conservative(x,self.rest,self.ea,self.stiffness,self.radius)+c[3])
        J[n:2*n,n:2*n]=inverse@matrix(c[4]); J[n:2*n,2*n+1]=(c[5]/np.repeat(self.mass,3))[:,None]
        J[2*n,2*n+1]=1.; J[2*n+1,:n]=c[6]/self.inertia; J[2*n+1,n:2*n]=c[7]/self.inertia; J[2*n+1,2*n+1]=c[8]/self.inertia
        J[2*n+2,:n]=c[9]; J[2*n+2,n:2*n]=c[10]; J[2*n+2,2*n+1]=c[11]; J[2*n+3,2*n+1]=torque(time)
        for node in self.pinned:
            for row in (*range(3*node,3*node+3),*range(n+3*node,n+3*node+3)): J.rows[row]=[]; J.data[row]=[]
        return J.tocsc()

    def energy(self,y):
        x,v,omega=self.unpack(y)
        return sum(g.evaluate(x,self.rest,self.ea,self.stiffness,self.radius)[1:3])+.5*np.sum(self.mass[:,None]*v*v)+.5*self.inertia*omega**2-np.sum(self.external_forces*x)

    def step(self,y,start,duration,torque,rtol=1e-7,deadline=None,banded=False,absolute_tolerances=None,full_newton=False,progress=None):
        n=3*len(self.mass)
        if not np.isfinite(start) or not np.isfinite(duration) or duration<=0 or not 3e-14<=rtol<.1: raise ValueError('invalid interval or tolerance')
        if y.shape!=(2*n+4,) or np.any(~np.isfinite(y)) or any(np.any(y[n+3*i:n+3*i+3]!=0) for i in self.pinned): raise ValueError('invalid state or fixed-node velocity')
        tolerances=AbsoluteTolerances.legacy(rtol) if absolute_tolerances is None else absolute_tolerances
        if not isinstance(tolerances,AbsoluteTolerances): raise ValueError('Expected dimensioned absolute tolerances')
        atol=tolerances.vector(n)
        if full_newton:
            from simulation.scripts.r13_full_newton_radau import advance
            return advance(self,y,start,duration,torque,rtol,atol,deadline,progress,banded)
        def fun(t,state):
            if deadline is not None and time.perf_counter()>deadline: raise RuntimeError('Radau case wall-time budget exceeded')
            return self.rhs(t,state,torque)
        method='Radau'
        if banded:
            from simulation.scripts.r13_bordered_radau import BorderedRadau
            method=BorderedRadau
        if progress is not None:
            from scipy.integrate import Radau
            base=Radau if method=='Radau' else method
            class Observed(base):
                def _step_impl(self):
                    result=super()._step_impl()
                    progress(dict(accepted_time=self.t,next_step=self.h_abs,nfev=self.nfev,njev=self.njev,nlu=self.nlu))
                    return result
            method=Observed
        solution=solve_ivp(fun,(start,start+duration),y,method=method,
                           jac=lambda t,state:self.jac(t,state,torque),rtol=rtol,atol=atol,max_step=duration)
        if not solution.success: raise RuntimeError(solution.message)
        return solution.y[:,-1].copy(),solution
