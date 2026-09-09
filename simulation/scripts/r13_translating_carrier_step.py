"""Experimental moving-center, orientation-locked carrier with one shaft rotor.

Four bordered DOFs (carrier XYZ and rotor angle). This is not an articulated
body: the orientation constraint supplies any required housing moment.
"""
import numpy as np
from scipy.linalg import solve_banded
from simulation.scripts import probe_r13_implicit_penalty as base
from simulation.scripts import r13_penalty_jacobian_probe as jac
from simulation.scripts import r13_rotating_implicit_forces as friction
from simulation.scripts import r13_rotating_implicit_values as force_values


def band_product(band,right):
    result=np.zeros_like(right); count=len(right)
    for offset in range(-5,6):
        columns=np.arange(max(0,-offset),min(count,count-offset))
        result[columns+offset]+=band[5+offset,columns,None]*right[columns]
    return result


def step(old,velocity,center,carrier_velocity,angle,omega,rest,mass,carrier_mass,inertia,ea,stiffness,radius,mu,epsilon,external,carrier_force,torque,dt,pinned=()):
    if any(not np.isfinite(value) or value<=0 for value in (carrier_mass,inertia,epsilon,dt)): raise ValueError('positive finite mass, inertia, epsilon and timestep required')
    if any(np.any(velocity[i]!=0) for i in pinned): raise ValueError('fixed endpoint has nonzero velocity')
    delta=dt*velocity.copy(); border=dt*np.r_[carrier_velocity,omega]; count=old.size
    fixed=np.array([3*i+j for i in pinned for j in range(3)],dtype=int); delta.ravel()[fixed]=0.
    E=np.tile(np.eye(3),(len(old),1)); bm=np.r_[np.full(3,carrier_mass),inertia]
    scale=2*mass/dt**2; scale=scale.copy(); scale[:-1]+=ea/rest+stiffness*rest; scale[1:]+=ea/rest+stiffness*rest
    scale=np.repeat(scale,3); scale[fixed]=1.; border_scale=2*bm/dt**2
    phases=sorted(set((max(epsilon,1e-3),max(epsilon,1e-4),max(epsilon,1e-5),epsilon)),reverse=True); phase=0
    def evaluate(d,b):
        relative_old=old-center; relative_delta=d-b[:3]
        conservative=base.forces(relative_old,relative_delta,rest,mass,ea,stiffness,radius,0.,epsilon,dt)[0]
        fr=force_values.evaluate(relative_old,relative_delta,b[3],rest,stiffness,radius,mu,phases[phase],dt)
        total=conservative+fr[0]
        rope=(2*mass[:,None]*(d-dt*velocity)/dt**2-total-external).ravel(); rope[fixed]=d.ravel()[fixed]
        small=2*bm*(b-dt*np.r_[carrier_velocity,omega])/dt**2-np.r_[-np.sum(total,axis=0)+carrier_force,fr[1]+torque]
        return rope,small,conservative,fr
    for iteration in range(240):
        r,rb,conservative,fr=evaluate(delta,border)
        error=max(float(np.max(abs(r))),float(np.max(abs(rb[:3]))),abs(rb[3])/radius)
        if error<1e-5:
            if phase==len(phases)-1: break
            phase+=1; continue
        relative_old=old-center; relative_delta=delta-border[:3]
        derivative=friction.evaluate(relative_old,relative_delta,border[3],rest,stiffness,radius,mu,phases[phase],dt)
        K=derivative[3].copy()
        for node,weight in ((.1127016653792583,5./18),(.5,4./9),(.8872983346207417,5./18)):
            K+=node*weight*jac.conservative(relative_old+node*relative_delta,rest,ea,stiffness,radius)
        A=-K.copy(); A[5]+=np.repeat(2*mass/dt**2,3)
        KE=band_product(K,E)
        # Accumulate E.T @ K directly; K need not be symmetric with friction.
        EK=np.zeros((3,count))
        for offset in range(-5,6):
            columns=np.arange(max(0,-offset),min(count,count-offset)); rows=columns+offset
            for axis in range(3): EK[axis,columns]+=E[rows,axis]*K[5+offset,columns]
        B=np.column_stack((KE,-derivative[4])); C=np.vstack((EK,-derivative[5]))
        D=np.diag(2*bm/dt**2); D[:3,:3]-=E.T@KE; D[:3,3]+=E.T@derivative[4]; D[3,:3]+=derivative[5]@E; D[3,3]-=derivative[6]
        for i in fixed:
            B[i]=0.
            for j in range(max(0,i-5),min(count,i+6)): A[5+i-j,j]=1. if i==j else 0.
        solutions=solve_banded((5,5),A,np.column_stack((-r,B))); solutions[fixed]=0.
        small=np.linalg.solve(D-C@solutions[:,1:],-rb-C@solutions[:,0]); correction=solutions[:,0]-solutions[:,1:]@small
        objective=np.linalg.norm(np.r_[r/scale,rb/border_scale])
        for power in range(25):
            factor=2.**(-power); proposal=delta+factor*correction.reshape(old.shape); proposal.ravel()[fixed]=0.; bproposal=border+factor*small
            rr,rrb,*_=evaluate(proposal,bproposal)
            if np.linalg.norm(np.r_[rr/scale,rrb/border_scale])<objective: delta=proposal; border=bproposal; break
        else: raise RuntimeError(f'translating carrier line search failed: {error} N-equivalent')
    else: raise RuntimeError(f'translating carrier Newton budget: {error} N-equivalent')
    new=old+delta; new_center=center+border[:3]
    before=base.contact.evaluate(old-center,rest,ea,stiffness,radius); after=base.contact.evaluate(new-new_center,rest,ea,stiffness,radius)
    quadrature=after[1]+after[2]-before[1]-before[2]+np.sum(conservative*(delta-border[:3]))
    return new,2*delta/dt-velocity,new_center,2*border[:3]/dt-carrier_velocity,angle+border[3],2*border[3]/dt-omega,fr[2],quadrature,error
