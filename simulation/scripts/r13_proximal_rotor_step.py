"""Experimental passive Coulomb split around an implicit conservative step.

Fixed carrier only. No friction regularization, hidden warm state, or adoption
into the accepted runtime. Iteration failure is an error, never silent slip.
"""
import numpy as np
from numba import njit
from simulation.src.odm_sim import r13_penalty_contact as contact
from simulation.scripts import probe_r13_implicit_penalty as conservative


class ContactFailure(RuntimeError):
    def __init__(self,message,witness):
        super().__init__(message); self.witness=witness


def adaptive_step(*args,max_depth=10,max_attempts=200,**kwargs):
    """Retry the complete split step, not only one failed force evaluation.

    External force/torque remain constant over this caller-owned interval.
    No accuracy claim follows from nonlinear convergence alone.
    """
    attempts=0
    def advance(values,depth):
        nonlocal attempts
        attempts+=1
        if attempts>max_attempts: raise RuntimeError('Adaptive split attempt budget exceeded')
        try: return step(*values,**kwargs)
        except RuntimeError:
            if depth>=max_depth: raise
            half=list(values); half[-1]*=.5
            first=advance(tuple(half),depth+1)
            half[:4]=first[:4]; last=advance(tuple(half),depth+1)
            return (*last[:4],first[4]+last[4],first[5]+last[5],max(first[6],last[6]),max(first[7],last[7]))
    result=advance(args,0)
    return result,attempts


@njit(cache=False)
def impulse(x,v,omega,mass,inverse_mass,inertia,normals,weights,normal_force,mu,dt,tolerance,max_iterations,warm=None):
    updated=v.copy(); spin=omega; impulses=np.zeros_like(normals)
    initial=.5*np.sum(mass[:,None]*v*v)+.5*inertia*omega**2
    if warm is not None:
        for i in range(len(weights)):
            w=weights[i]; p=(1-w)*x[i]+w*x[i+1]; arm=np.array([-p[1],p[0],0.])
            seed=warm[i]-np.dot(warm[i],normals[i])*normals[i]
            norm=np.sqrt(np.dot(seed,seed)); bound=mu*normal_force[i]*dt
            if norm>bound: seed*=bound/norm
            impulses[i]=seed
            updated[i]+=(1-w)*seed*inverse_mass[i]; updated[i+1]+=w*seed*inverse_mass[i+1]
            spin-=np.dot(arm,seed)/inertia
        if .5*np.sum(mass[:,None]*updated*updated)+.5*inertia*spin**2>initial:
            updated=v.copy(); spin=omega; impulses[:]=0.
    residual=0.
    for iteration in range(max_iterations):
        for i in range(len(weights)):
            w=weights[i]; n=normals[i]; p=(1-w)*x[i]+w*x[i+1]; arm=np.array([-p[1],p[0],0.])
            mobility=(1-w)**2*inverse_mass[i]+w*w*inverse_mass[i+1]
            lipschitz=mobility+np.dot(arm,arm)/inertia
            if lipschitz==0.: continue
            relative=(1-w)*updated[i]+w*updated[i+1]-spin*arm
            tangent=relative-np.dot(relative,n)*n
            proposed=impulses[i]-tangent/lipschitz
            proposed-=np.dot(proposed,n)*n
            bound=mu*normal_force[i]*dt; norm=np.sqrt(np.dot(proposed,proposed))
            if norm>bound: proposed*=bound/norm
            change=proposed-impulses[i]; impulses[i]=proposed
            updated[i]+=(1-w)*change*inverse_mass[i]; updated[i+1]+=w*change*inverse_mass[i+1]
            spin-=np.dot(arm,change)/inertia
        residual=0.
        for i in range(len(weights)):
            w=weights[i]; n=normals[i]; p=(1-w)*x[i]+w*x[i+1]; arm=np.array([-p[1],p[0],0.])
            lipschitz=(1-w)**2*inverse_mass[i]+w*w*inverse_mass[i+1]+np.dot(arm,arm)/inertia
            if lipschitz==0.: continue
            relative=(1-w)*updated[i]+w*updated[i+1]-spin*arm
            tangent=relative-np.dot(relative,n)*n
            proposed=impulses[i]-tangent/lipschitz; proposed-=np.dot(proposed,n)*n
            bound=mu*normal_force[i]*dt; norm=np.sqrt(np.dot(proposed,proposed))
            if norm>bound: proposed*=bound/norm
            residual=max(residual,np.sqrt(np.dot(proposed-impulses[i],proposed-impulses[i]))*lipschitz)
        if residual<=tolerance: break
    final=.5*np.sum(mass[:,None]*updated*updated)+.5*inertia*spin**2
    return updated,spin,initial-final,residual,iteration+1


def step(x,v,angle,omega,rest,mass,inertia,ea,stiffness,radius,mu,external,torque,dt,pinned=(),tolerance=1e-10,max_iterations=20000,oracle=False,discrete_gradient=False):
    if not np.isfinite(inertia) or inertia<=0: raise ValueError('positive inertia required')
    if not np.isfinite(dt) or dt<=0: raise ValueError('positive timestep required')
    if not np.isfinite(mu) or mu<0: raise ValueError('nonnegative friction required')
    if np.any(~np.isfinite(mass)) or np.any(mass<=0): raise ValueError('positive masses required')
    if not np.isfinite(tolerance) or tolerance<=0 or max_iterations<1: raise ValueError('invalid solver budget')
    if any(int(i)!=i or i<0 or i>=len(x) for i in pinned): raise ValueError('invalid pinned node')
    if any(np.any(v[i]!=0) for i in pinned): raise ValueError('pinned velocity must be zero')
    inverse_mass=1/mass.copy(); inverse_mass[list(pinned)]=0.
    def kick(position,velocity,spin):
        values=contact.evaluate(position,rest,ea,stiffness,radius)
        witness={'x':position,'v':velocity,'omega':spin,'mass':mass,'inverse_mass':inverse_mass,'inertia':inertia,
                 'normals':values[3],'weights':values[4],'normal_force':values[5],'mu':mu,'dt':dt/2,'tolerance':tolerance}
        warm=None
        if oracle:
            from simulation.scripts.r13_sparse_rotor_oracle import solve
            try: warm,_=solve(position,velocity,spin,inverse_mass,inertia,*values[3:6],mu,dt/2)
            except Exception as exc: raise ContactFailure(str(exc),witness) from exc
        result=impulse(position,velocity,spin,mass,inverse_mass,inertia,*values[3:6],mu,dt/2,tolerance,max_iterations,warm)
        if result[3]>tolerance: raise ContactFailure(f'Coulomb impulse failed final shared-state certificate: {result[3]:.6g} m/s',witness)
        if result[2]<-1e-12: raise RuntimeError('Coulomb impulse added kinetic energy')
        return result
    first=kick(x,v,omega)
    kernel=conservative
    if discrete_gradient:
        from simulation.scripts import r13_discrete_gradient_step as kernel
    new,velocity,_,loss,quadrature,error,iterations,calls=kernel.step(
        x,first[0],rest,mass,ea,stiffness,radius,0.,1e-6,external,dt,pinned=pinned,theta=.5)
    half_spin=first[1]+dt*torque/(2*inertia)
    new_angle=angle+dt*half_spin
    last=kick(new,velocity,first[1]+dt*torque/inertia)
    return new,last[0],new_angle,last[1],first[2]+last[2],quadrature,max(first[3],last[3]),max(first[4],last[4])
