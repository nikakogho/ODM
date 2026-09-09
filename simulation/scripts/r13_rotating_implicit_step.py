"""Experimental bordered midpoint solve: elastic cable plus fixed-axis rotor."""
import numpy as np
from scipy.linalg import solve_banded
from simulation.scripts import probe_r13_implicit_penalty as base
from simulation.scripts import r13_penalty_jacobian_probe as jac
from simulation.scripts import r13_rotating_implicit_forces as friction
from simulation.scripts import r13_rotating_implicit_values as force_values


def step(old,velocity,angle,omega,rest,mass,inertia,ea,stiffness,radius,mu,epsilon,external,torque,dt,pinned=()):
    if not np.isfinite(inertia) or inertia<=0 or not np.isfinite(dt) or dt<=0: raise ValueError('positive finite inertia and timestep required')
    if not np.isfinite(epsilon) or epsilon<=0: raise ValueError('positive finite regularization required')
    if any(np.any(velocity[i]!=0) for i in pinned): raise ValueError('fixed node has nonzero velocity')
    delta=dt*velocity.copy(); spin_delta=dt*omega; count=old.size
    fixed=np.array([3*i+j for i in pinned for j in range(3)],dtype=int); delta.ravel()[fixed]=0.
    scale=2*mass/dt**2; scale=scale.copy(); scale[:-1]+=ea/rest+stiffness*rest; scale[1:]+=ea/rest+stiffness*rest
    scale=np.repeat(scale,3); scale[fixed]=1.; rotor_scale=max(2*inertia/dt**2,1e-12)
    phases=sorted(set((max(epsilon,1e-3),max(epsilon,1e-4),max(epsilon,1e-5),epsilon)),reverse=True); phase=0
    def evaluate(d,s):
        conservative=base.forces(old,d,rest,mass,ea,stiffness,radius,0.,epsilon,dt)[0]
        result=force_values.evaluate(old,d,s,rest,stiffness,radius,mu,phases[phase],dt)
        rope=(2*mass[:,None]*(d-dt*velocity)/dt**2-conservative-result[0]-external).ravel()
        rope[fixed]=d.ravel()[fixed]
        rotor=2*inertia*(s-dt*omega)/dt**2-result[1]-torque
        return rope,rotor,conservative,result
    calls=0
    for iteration in range(240):
        r,rr,conservative,result=evaluate(delta,spin_delta); calls+=1
        error=max(float(np.max(np.abs(r))),abs(rr)/radius)
        if error<1e-5:
            if phase==len(phases)-1: break
            phase+=1; continue
        derivative=friction.evaluate(old,delta,spin_delta,rest,stiffness,radius,mu,phases[phase],dt)
        band=-derivative[3].copy(); column=-derivative[4].copy(); row=-derivative[5].copy(); corner=2*inertia/dt**2-derivative[6]
        for node,weight in ((.1127016653792583,5./18),(.5,4./9),(.8872983346207417,5./18)):
            band-=node*weight*jac.conservative(old+node*delta,rest,ea,stiffness,radius)
        band[5]+=np.repeat(2*mass/dt**2,3)
        for i in fixed:
            column[i]=0.
            for j in range(max(0,i-5),min(count,i+6)): band[5+i-j,j]=1. if i==j else 0.
        solutions=solve_banded((5,5),band,np.column_stack((-r,column)))
        # Exact prescribed DOFs are eliminated, not accepted with solver roundoff.
        solutions[fixed]=0.
        correction=solutions[:,0]; response=solutions[:,1]
        schur=corner-row@response
        if not np.isfinite(schur) or abs(schur)<1e-20: raise RuntimeError('singular rotor Schur complement')
        rotation=(-rr-row@correction)/schur; correction-=response*rotation
        objective=np.linalg.norm(np.r_[r/scale,rr/rotor_scale*radius])
        for power in range(25):
            factor=2.**(-power); proposal=delta+factor*correction.reshape(old.shape); spin_proposal=spin_delta+factor*rotation
            proposal.ravel()[fixed]=0.
            trial,tr,*_=evaluate(proposal,spin_proposal); calls+=1
            if np.linalg.norm(np.r_[trial/scale,tr/rotor_scale*radius])<objective:
                delta=proposal; spin_delta=spin_proposal; break
        else: raise RuntimeError(f'rotating Newton line search failed: {error} N-equivalent')
    else: raise RuntimeError(f'rotating Newton budget exceeded: {error} N-equivalent')
    new=old+delta; final_velocity=2*delta/dt-velocity; final_spin=2*spin_delta/dt-omega
    before=base.contact.evaluate(old,rest,ea,stiffness,radius); after=base.contact.evaluate(new,rest,ea,stiffness,radius)
    quadrature=after[1]+after[2]-before[1]-before[2]+np.sum(conservative*delta)
    return new,final_velocity,angle+spin_delta,final_spin,result[2],quadrature,error,iteration+1,calls
