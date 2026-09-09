"""Experimental energy/moment-consistent fixed-carrier conservative step."""
import numpy as np
from scipy.linalg import solve_banded
from simulation.scripts.r13_discrete_gradient_contact import forces
from simulation.src.odm_sim.r13_penalty_contact import evaluate


def tangent(old,new,rest,ea,stiffness,radius,step_size=1e-10):
    size=old.size; band=np.zeros((11,size)); h=step_size
    for color in range(9):
        direction=np.zeros(size); direction[color::9]=h; direction=direction.reshape(old.shape)
        derivative=(forces(old,new+direction,rest,ea,stiffness,radius)-forces(old,new-direction,rest,ea,stiffness,radius)).ravel()/(2*h)
        for column in range(color,size,9):
            # Support is three neighboring NODE blocks, not every row in the
            # enclosing scalar band. The latter mixes adjacent color sources.
            for row in range(max(0,3*(column//3-1)),min(size,3*(column//3+2))):
                band[5+row-column,column]=derivative[row]
    return band


def step(old,velocity,rest,mass,ea,stiffness,radius,mu,epsilon,external,dt,pinned=(),theta=.5,force_tolerance=1e-5):
    if mu!=0 or theta!=.5: raise ValueError('Conservative midpoint only')
    if not np.isfinite(dt) or dt<=0 or np.any(mass<=0): raise ValueError('positive timestep/masses required')
    if any(np.any(velocity[i]!=0) for i in pinned): raise ValueError('fixed endpoints must be stationary')
    delta=dt*velocity.copy(); size=old.size; fixed=np.array([3*i+j for i in pinned for j in range(3)],dtype=int)
    delta.ravel()[fixed]=0.; inertia=np.repeat(2*mass/dt**2,3)
    scale=2*mass/dt**2; scale=scale.copy(); scale[:-1]+=ea/rest+stiffness*rest; scale[1:]+=ea/rest+stiffness*rest
    scale=np.repeat(scale,3); scale[fixed]=1.
    def residual(d):
        f=forces(old,old+d,rest,ea,stiffness,radius)
        r=(2*mass[:,None]*(d-dt*velocity)/dt**2-f-external).ravel(); r[fixed]=d.ravel()[fixed]
        return r
    calls=0
    for iteration in range(100):
        r=residual(delta); calls+=1; error=float(max(abs(r)))
        if error<force_tolerance: break
        band=-tangent(old,old+delta,rest,ea,stiffness,radius); calls+=18
        band[5]+=inertia
        for row in fixed:
            for col in range(max(0,row-5),min(size,row+6)): band[5+row-col,col]=1. if row==col else 0.
        for offset in range(-5,6):
            cols=np.arange(max(0,-offset),min(size,size-offset)); band[5+offset,cols]/=scale[cols+offset]
        change=solve_banded((5,5),band,-r/scale); change[fixed]=0.
        objective=np.linalg.norm(r/scale)
        for half in range(30):
            proposal=delta+change.reshape(old.shape)*2.**(-half); proposal.ravel()[fixed]=0.
            trial=residual(proposal); calls+=1
            if np.linalg.norm(trial/scale)<objective: delta=proposal; break
        else: raise RuntimeError(f'Discrete-gradient line search failed: {error:.6g} N')
    else: raise RuntimeError(f'Discrete-gradient iteration limit: {error:.6g} N')
    new=old+delta; v=2*delta/dt-velocity
    f=forces(old,new,rest,ea,stiffness,radius)
    defect=sum(evaluate(new,rest,ea,stiffness,radius)[1:3])-sum(evaluate(old,rest,ea,stiffness,radius)[1:3])+np.sum(f*delta)
    return new,v,0.,0.,defect,error,iteration+1,calls
