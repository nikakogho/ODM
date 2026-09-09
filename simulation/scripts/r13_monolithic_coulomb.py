"""Small dense reference for unsplit endpoint Coulomb/discrete-gradient motion.

First order, with explicitly reported algorithmic loss. Not accepted runtime.
The Model epsilon is unused: contact is a nonsmooth disk projection equation.
"""
from dataclasses import dataclass
import time
import numpy as np
from scipy.optimize import root
from simulation.scripts import r13_penalty_jacobian_probe as geometry
from simulation.scripts.r13_discrete_gradient_contact import forces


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


def step(model,x,v,angle,omega,dt,torque=0.,tolerance=1e-9,max_calls=10000,deadline=None):
    x=np.array(x,dtype=float,copy=True); v=np.array(v,dtype=float,copy=True)
    count=len(model.mass); n=3*count; radius=model.radius
    if count<2 or x.shape!=(count,3) or v.shape!=x.shape or np.any(~np.isfinite(x)) or np.any(~np.isfinite(v)):
        raise ValueError('Finite node geometry and velocities required')
    if any(isinstance(t,bool) or not np.isscalar(t) or not np.isfinite(t) for t in (angle,omega,dt,torque,tolerance)) or dt<=0 or tolerance<=0 or isinstance(max_calls,bool) or not isinstance(max_calls,int) or max_calls<1:
        raise ValueError('Invalid step or nonlinear tolerance')
    if any(np.any(v[i]!=0) for i in model.pinned): raise ValueError('Pinned velocity must be zero')
    inverse=1/model.mass.copy(); inverse[list(model.pinned)]=0.; rho=np.ones(count)
    for i in range(count-1):
        w,normal,*_=geometry.geometry(x[i],x[i+1],model.rest[i],model.stiffness,radius)
        point=w[0]*x[i]+w[1]*x[i+1]; arm=np.cross([0.,0.,1.],point)
        mobility=w[0]**2*inverse[i]+w[1]**2*inverse[i+1]+arm@arm/model.inertia
        rho[i]=1/max(mobility,1e-30)
    calls=0
    def evaluate(z,details=False):
        nonlocal calls
        calls+=1
        if deadline is not None and time.perf_counter()>deadline: raise TimeoutError('Monolithic Coulomb deadline exceeded')
        if calls>max_calls: raise RuntimeError('Monolithic Coulomb evaluation budget exceeded')
        velocity=z[:n].reshape(count,3); impulses=z[n:2*n].reshape(count,3)*rho[:,None]
        spin=z[-1]/radius; new=x+dt*velocity
        conservative=forces(x,new,model.rest,model.ea,model.stiffness,radius)
        cable_impulse=np.zeros_like(x); rotational=0.; heat=0.; contact_residual=np.zeros_like(x)
        for i in range(count-1):
            w,normal,_,_,pressure,_=geometry.geometry(new[i],new[i+1],model.rest[i],model.stiffness,radius)
            point=w[0]*new[i]+w[1]*new[i+1]; arm=np.cross([0.,0.,1.],point)
            relative=w[0]*velocity[i]+w[1]*velocity[i+1]-spin*arm
            tangent=relative-normal*(normal@relative)
            proposed=impulses[i]-rho[i]*tangent; proposed-=normal*(normal@proposed)
            bound=model.mu*pressure*dt; length=np.linalg.norm(proposed)
            if length>bound: proposed*=bound/length
            contact_residual[i]=(impulses[i]-proposed)/rho[i]
            cable_impulse[i]+=w[0]*impulses[i]; cable_impulse[i+1]+=w[1]*impulses[i]
            rotational+=arm@impulses[i]; heat-=impulses[i]@relative
        contact_residual[-1]=z[n:2*n].reshape(count,3)[-1]
        momentum=velocity-v-inverse[:,None]*(dt*(conservative+model.external_forces)+cable_impulse)
        for i in model.pinned: momentum[i]=velocity[i]
        spin_residual=radius*(spin-omega-(dt*torque-rotational)/model.inertia)
        residual=np.r_[momentum.ravel(),contact_residual.ravel(),spin_residual]
        if details: return residual,new,velocity,spin,impulses,conservative,cable_impulse,heat
        return residual
    guess=np.r_[v.ravel(),np.zeros(n),radius*omega]
    solution=root(evaluate,guess,method='hybr',options={'xtol':1e-10,'maxfev':max_calls})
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
                  float(shaft_work),float(external_work),float(defect),float(angular_defect),certificate,calls)
