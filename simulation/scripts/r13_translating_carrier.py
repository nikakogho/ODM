"""Dense common translation/contact reference; carrier orientation is prescribed.

All cable and carrier velocities and Coulomb impulses are solved together.
This is a D1 precursor, not the rotating/articulated supported runtime.
"""
from dataclasses import dataclass
import time
import numpy as np
from numba import njit
from scipy.optimize import root
from simulation.scripts.r13_incremental_discrete_gradient import forces
from simulation.scripts.r13_monolithic_coulomb import contact_values
from simulation.scripts import r13_penalty_jacobian_probe as geometry


@dataclass(frozen=True)
class State:
    positions: np.ndarray
    velocity: np.ndarray
    carrier_position: np.ndarray
    carrier_velocity: np.ndarray
    angle: float
    omega: float

    def __post_init__(self):
        for key in ('positions','velocity','carrier_position','carrier_velocity'):
            value=np.array(getattr(self,key),dtype=float,copy=True)
            if not np.all(np.isfinite(value)): raise ValueError('Finite state required')
            value.flags.writeable=False; object.__setattr__(self,key,value)
        if self.positions.ndim!=2 or self.positions.shape[1]!=3 or self.velocity.shape!=self.positions.shape or self.carrier_position.shape!=(3,) or self.carrier_velocity.shape!=(3,):
            raise ValueError('Carrier and node state dimensions disagree')
        for value in (self.angle,self.omega):
            if isinstance(value,bool) or not np.isscalar(value) or not np.isfinite(value): raise ValueError('Finite scalar angles/speeds required')


@njit(cache=False)
def evaluate(z,x,v,c,u,rest,mass,inverse,body_inverse,inertia,ea,stiffness,radius,mu,external,body_force,pinned,rho,dt,torque,omega):
    count=len(mass); n=3*count; velocity=z[:n].reshape(count,3).copy()
    for i in range(count):
        if pinned[i]: velocity[i]=0.
    carrier=np.array([z[2*n],z[2*n+2],z[2*n+3]])
    if body_inverse==0: carrier[:]=0.
    spin=z[2*n+1]/radius; impulses=z[n:2*n].reshape(count,3)*rho[:,None]
    old_local=x-c; increment=dt*(velocity-carrier); local=old_local+increment
    conservative=forces(old_local,increment,rest,ea,stiffness,radius)
    cable=np.zeros_like(x); rotational=0.; heat=0.; contact=np.zeros_like(x); rotational_parts=np.zeros(count)
    for i in range(count-1):
        w,normal,pressure=contact_values(local[i],local[i+1],rest[i],stiffness,radius)
        point=w[0]*local[i]+w[1]*local[i+1]; arm=np.array([-point[1],point[0],0.])
        relative=w[0]*velocity[i]+w[1]*velocity[i+1]-carrier-spin*arm
        tangent=relative-normal*np.dot(normal,relative)
        proposed=impulses[i]-rho[i]*tangent; proposed-=normal*np.dot(normal,proposed)
        bound=mu*pressure*dt; length=np.sqrt(np.dot(proposed,proposed))
        if length>bound: proposed*=bound/length
        contact[i]=(impulses[i]-proposed)/rho[i]
        cable[i]+=w[0]*impulses[i]; cable[i+1]+=w[1]*impulses[i]
        rotational_parts[i]=np.dot(arm,impulses[i]); rotational+=rotational_parts[i]; heat-=np.dot(impulses[i],relative)
    contact[-1]=z[n:2*n].reshape(count,3)[-1]
    momentum=velocity-v-inverse[:,None]*(dt*(conservative+external)+cable)
    raw_momentum=velocity-v-(dt*(conservative+external)+cable)/mass[:,None]
    for i in range(count):
        if pinned[i]: momentum[i]=z[3*i:3*i+3]
    body=carrier-u-body_inverse*(dt*body_force-np.sum(dt*conservative+cable,axis=0))
    if body_inverse==0: body=np.array([z[2*n],z[2*n+2],z[2*n+3]])
    rotor=radius*(spin-omega-(dt*torque-rotational)/inertia)
    residual=np.concatenate((momentum.ravel(),contact.ravel(),np.array([body[0],rotor,body[1],body[2]])))
    return residual,velocity,carrier,spin,impulses,conservative,cable,heat,rotational,raw_momentum,rotational_parts


def step(model,state,carrier_mass,dt,*,torque=0.,carrier_force=(0.,0.,0.),fixed_carrier=False,tolerance=1e-9,deadline=None,solver='dense'):
    if not isinstance(state,State): raise ValueError('Explicit state required')
    for value in (carrier_mass,dt,tolerance,torque):
        if isinstance(value,bool) or not np.isscalar(value) or not np.isfinite(value): raise ValueError('Finite numeric controls required')
    if carrier_mass<=0 or dt<=0 or tolerance<=0 or type(fixed_carrier) is not bool: raise ValueError('Positive mass/step/tolerance and boolean constraint required')
    force=np.array(carrier_force,dtype=float)
    if force.shape!=(3,) or not np.all(np.isfinite(force)): raise ValueError('Finite world carrier force required')
    x=state.positions; v=state.velocity; c=state.carrier_position; u=state.carrier_velocity; count=len(model.mass); n=x.size
    if solver not in ('dense','banded'): raise ValueError('Unknown carrier solver')
    if count!=len(x) or count<2 or (solver=='dense' and count>64): raise ValueError('At least two owned nodes required; dense precursor is limited to 64')
    if fixed_carrier and np.any(u!=0): raise ValueError('Fixed carrier cannot start moving')
    if any(np.any(v[i]!=0) for i in model.pinned): raise ValueError('Pinned velocity must be zero')
    inverse=1/model.mass.copy(); inverse[list(model.pinned)]=0.; body_inverse=0. if fixed_carrier else 1/carrier_mass
    pinned=np.zeros(count,dtype=np.bool_); pinned[list(model.pinned)]=True; rho=np.ones(count)
    for i in range(count-1):
        w,normal,pressure=contact_values(x[i]-c,x[i+1]-c,model.rest[i],model.stiffness,model.radius)
        point=w[0]*(x[i]-c)+w[1]*(x[i+1]-c)
        mobility=w[0]**2*inverse[i]+w[1]**2*inverse[i+1]+body_inverse+(point[0]**2+point[1]**2)/model.inertia
        rho[i]=1/max(mobility,1e-30)
    calls=0
    def residual(z,details=False):
        nonlocal calls
        calls+=1
        if deadline is not None and time.perf_counter()>deadline: raise TimeoutError('Carrier root deadline exceeded')
        if calls>15000: raise RuntimeError('Carrier root evaluation budget exceeded')
        result=evaluate(z,x,v,c,u,model.rest,model.mass,inverse,body_inverse,model.inertia,model.ea,model.stiffness,model.radius,model.mu,
                        model.external_forces,force,pinned,rho,dt,torque,state.omega)
        return result if details else result[0]
    guess=np.r_[v.ravel(),np.zeros(n),u[0],model.radius*state.omega,u[1],u[2]]
    if solver=='dense': solution=root(residual,guess,method='hybr',options={'xtol':1e-10,'maxfev':15000})
    else:
        from simulation.scripts.r13_translating_jacobian import solve
        solution=solve(lambda z:residual(z,True),guess,model.mass,pinned,body_inverse,model.radius,model.inertia,tolerance)
    r,vv,uu,ww,impulses,conservative,cable,heat,rotational,raw,parts=residual(solution.x,True)
    certificate=float(np.max(abs(r)))
    if not np.isfinite(certificate) or certificate>tolerance: raise RuntimeError(f'Carrier root residual {certificate:g}: {solution.message}')
    result=State(x+dt*vv,vv,c+dt*uu,uu,state.angle+dt*ww,float(ww))
    def energy(s):
        potential=sum(geometry.evaluate(s.positions-s.carrier_position,model.rest,model.ea,model.stiffness,model.radius)[1:3])
        return potential+.5*np.sum(model.mass[:,None]*s.velocity**2)+.5*carrier_mass*np.dot(s.carrier_velocity,s.carrier_velocity)+.5*model.inertia*s.omega**2
    loss=.5*np.sum(model.mass[:,None]*(vv-v)**2)+.5*carrier_mass*np.sum((uu-u)**2)+.5*model.inertia*(ww-state.omega)**2
    work=dt*(np.sum(model.external_forces*vv)+np.dot(force,uu)+torque*ww)
    pins=np.zeros_like(x)
    for i in model.pinned: pins[i]=model.mass[i]*(vv[i]-v[i])-dt*(conservative[i]+model.external_forces[i])-cable[i]
    hold=-dt*force+np.sum(dt*conservative+cable,axis=0) if fixed_carrier else np.zeros(3)
    linear=np.sum(model.mass[:,None]*(vv-v),axis=0)+carrier_mass*(uu-u)-dt*(np.sum(model.external_forces,axis=0)+force)-np.sum(pins,axis=0)-hold
    local=result.positions-result.carrier_position
    orientation_hold=np.sum(np.cross(local,dt*conservative+cable),axis=0)-np.array([0.,0.,rotational])
    if heat < -1e-10: raise RuntimeError('Carrier contact produced negative heat')
    return dict(state=result,impulses=impulses[:-1].copy(),friction_heat_J=float(heat),algorithmic_loss_J=float(loss),external_work_J=float(work),
                energy_defect_J=float(energy(result)-energy(state)+heat+loss-work),linear_momentum_defect_Ns=linear,
                carrier_translation_constraint_impulse_Ns=hold,carrier_orientation_constraint_impulse_Nms=orientation_hold,
                residual_m_s=certificate,calls=calls,
                scope='Common translating carrier with prescribed z-axis orientation; external shaft torque. No articulated/rotating body, tail-drive, storage or supported-runtime seal.')
