"""Small dense reference for unsplit endpoint Coulomb/discrete-gradient motion.

First order, with explicitly reported algorithmic loss. Not accepted runtime.
The Model epsilon is unused: contact is a nonsmooth disk projection equation.
"""
from dataclasses import dataclass
import time
import numpy as np
from scipy.optimize import root
from numba import njit
from simulation.scripts import r13_penalty_jacobian_probe as geometry
from simulation.scripts.r13_incremental_discrete_gradient import forces


@dataclass(frozen=True)
class Result:
    positions: np.ndarray
    velocity: np.ndarray
    angle: float
    omega: float
    impulses: np.ndarray
    friction_heat_J: float
    algorithmic_loss_J: float
    shaft_work_J: float
    external_work_J: float
    energy_defect_J: float
    axial_angular_defect_Nms: float
    residual_m_s: float
    calls: int
    rejected_root_attempts: tuple = ()


@njit(cache=False)
def contact_values(a,b,reference,stiffness,radius):
    # Same closest-segment geometry as geometry.geometry, without its unused
    # derivative tensors. This is a value evaluation, not a new contact law.
    d=b-a; dxy=d.copy(); dxy[2]=0.; axy=a.copy(); axy[2]=0.
    denominator=geometry.dot(dxy,dxy)
    t=.5 if denominator<1e-28 else min(1.,max(0.,-geometry.dot(axy,dxy)/denominator))
    r=axy+t*dxy; rho=np.sqrt(geometry.dot(r,r))
    normal=r/rho; weights=np.array([1-t,t])
    return weights,normal,stiffness*reference*max(0.,radius-rho)


@njit(cache=False)
def evaluate_state(z,x,v,rest,mass,inverse,inertia,ea,stiffness,radius,mu,external,pinned,rho,dt,torque,omega):
    count=len(mass); n=3*count
    velocity=z[:n].reshape(count,3).copy(); impulses=z[n:2*n].reshape(count,3)*rho[:,None]
    # Fixed coordinates are excluded from the physical trial state. Their
    # auxiliary solver slots have identity equations, not projected dynamics.
    for i in range(count):
        if pinned[i]: velocity[i]=0.
    spin=z[2*n+1]/radius; new=x+dt*velocity
    conservative=forces(x,dt*velocity,rest,ea,stiffness,radius)
    cable_impulse=np.zeros_like(x); rotational=0.; heat=0.; contact_residual=np.zeros_like(x)
    for i in range(count-1):
        w,normal,pressure=contact_values(new[i],new[i+1],rest[i],stiffness,radius)
        point=w[0]*new[i]+w[1]*new[i+1]; arm=np.array([-point[1],point[0],0.])
        relative=w[0]*velocity[i]+w[1]*velocity[i+1]-spin*arm
        tangent=relative-normal*np.dot(normal,relative)
        proposed=impulses[i]-rho[i]*tangent; proposed-=normal*np.dot(normal,proposed)
        bound=mu*pressure*dt; length=np.sqrt(np.dot(proposed,proposed))
        if length>bound: proposed*=bound/length
        contact_residual[i]=(impulses[i]-proposed)/rho[i]
        cable_impulse[i]+=w[0]*impulses[i]; cable_impulse[i+1]+=w[1]*impulses[i]
        rotational+=np.dot(arm,impulses[i]); heat-=np.dot(impulses[i],relative)
    contact_residual[-1]=z[n:2*n].reshape(count,3)[-1]
    momentum=velocity-v-inverse[:,None]*(dt*(conservative+external)+cable_impulse)
    for i in range(count):
        if pinned[i]: momentum[i]=z[3*i:3*i+3]
    spin_residual=radius*(spin-omega-(dt*torque-rotational)/inertia)
    residual=np.concatenate((momentum.ravel(),contact_residual.ravel(),np.array([z[2*n],spin_residual,z[2*n+2],z[2*n+3]])))
    return residual,new,velocity,spin,impulses,conservative,cable_impulse,heat


@njit(cache=False)
def contact_scaling(x,rest,inverse,inertia,stiffness,radius):
    rho=np.ones(len(x))
    for i in range(len(x)-1):
        w,normal,_=contact_values(x[i],x[i+1],rest[i],stiffness,radius)
        point=w[0]*x[i]+w[1]*x[i+1]
        mobility=w[0]**2*inverse[i]+w[1]**2*inverse[i+1]+(point[0]**2+point[1]**2)/inertia
        rho[i]=1/max(mobility,1e-30)
    return rho


def step(model,x,v,angle,omega,dt,torque=0.,tolerance=1e-9,max_calls=10000,deadline=None,solver='dense',impulse_guess=None):
    x=np.array(x,dtype=float,copy=True); v=np.array(v,dtype=float,copy=True)
    count=len(model.mass); n=3*count; radius=model.radius
    if count<2 or x.shape!=(count,3) or v.shape!=x.shape or np.any(~np.isfinite(x)) or np.any(~np.isfinite(v)):
        raise ValueError('Finite node geometry and velocities required')
    if any(isinstance(t,bool) or not np.isscalar(t) or not np.isfinite(t) for t in (angle,omega,dt,torque,tolerance)) or dt<=0 or tolerance<=0 or isinstance(max_calls,bool) or not isinstance(max_calls,int) or max_calls<1:
        raise ValueError('Invalid step or nonlinear tolerance')
    if any(np.any(v[i]!=0) for i in model.pinned): raise ValueError('Pinned velocity must be zero')
    if solver not in ('dense','banded'): raise ValueError('Unknown root solver')
    if impulse_guess is not None:
        impulse_guess=np.array(impulse_guess,dtype=float,copy=True)
        if impulse_guess.shape!=(count-1,3) or not np.all(np.isfinite(impulse_guess)):
            raise ValueError('Impulse guess must contain one finite world impulse per element')
    inverse=1/model.mass.copy(); inverse[list(model.pinned)]=0.
    pinned=np.zeros(count,dtype=np.bool_); pinned[list(model.pinned)]=True
    rho=contact_scaling(x,model.rest,inverse,model.inertia,model.stiffness,radius)
    calls=0
    def evaluate(z,details=False):
        nonlocal calls
        calls+=1
        if deadline is not None and time.perf_counter()>deadline: raise TimeoutError('Monolithic Coulomb deadline exceeded')
        if calls>max_calls: raise RuntimeError('Monolithic Coulomb evaluation budget exceeded')
        result=evaluate_state(z,x,v,model.rest,model.mass,inverse,model.inertia,model.ea,model.stiffness,radius,model.mu,
                              model.external_forces,pinned,rho,dt,torque,omega)
        return result if details else result[0]
    guess=np.r_[v.ravel(),np.zeros(n+4)]; guess[2*n+1]=radius*omega
    if impulse_guess is not None: guess[n:2*n-3]=(impulse_guess/rho[:-1,None]).ravel()
    rejected=[]
    if solver=='dense': solution=root(evaluate,guess,method='hybr',options={'xtol':1e-10,'maxfev':max_calls})
    else:
        from simulation.scripts.r13_monolithic_jacobian import solve,NewtonFailure
        try:
            solution=solve(evaluate,guess,x,dt,model.rest,radius,model.stiffness,model.inertia,rho,tolerance,pinned,inverse,model.mu)
        except NewtonFailure as exc:
            if impulse_guess is None: raise
            rejected.append(exc.witness)
            # Restart only the algebraic guess, not time or physics. Shared
            # evaluation/deadline budgets and the original certificate apply.
            cold=guess.copy(); cold[n:2*n]=0.
            solution=solve(evaluate,cold,x,dt,model.rest,radius,model.stiffness,model.inertia,rho,tolerance,pinned,inverse,model.mu)
    residual,new,velocity,spin,impulses,conservative,cable_impulse,heat=evaluate(solution.x,True)
    certificate=float(np.max(abs(residual)))
    if not np.isfinite(certificate) or certificate>tolerance: raise RuntimeError(f'Monolithic root residual {certificate:g} m/s; {solution.message}')
    algorithmic=.5*np.sum(model.mass[:,None]*(velocity-v)**2)+.5*model.inertia*(spin-omega)**2
    shaft_work=dt*torque*spin; external_work=dt*np.sum(model.external_forces*velocity)
    def energy(position,speed,rotor):
        return sum(geometry.evaluate(position,model.rest,model.ea,model.stiffness,radius)[1:3])+.5*np.sum(model.mass[:,None]*speed**2)+.5*model.inertia*rotor**2
    defect=energy(new,velocity,spin)-energy(x,v,omega)+heat+algorithmic-shaft_work-external_work
    reactions=np.zeros_like(x)
    for i in model.pinned: reactions[i]=model.mass[i]*(velocity[i]-v[i])-dt*(conservative[i]+model.external_forces[i])-cable_impulse[i]
    angular=lambda position,speed,rotor:np.sum(np.cross(position,model.mass[:,None]*speed)[:,2])+model.inertia*rotor
    external_angular=dt*torque+np.sum(np.cross(new,dt*model.external_forces+reactions)[:,2])
    angular_defect=angular(new,velocity,spin)-angular(x,v,omega)-external_angular
    if heat < -1e-10: raise RuntimeError('Endpoint contact produced negative friction heat')
    return Result(new.copy(),velocity.copy(),angle+dt*spin,float(spin),impulses[:-1].copy(),float(heat),float(algorithmic),
                  float(shaft_work),float(external_work),float(defect),float(angular_defect),certificate,calls,tuple(rejected))
