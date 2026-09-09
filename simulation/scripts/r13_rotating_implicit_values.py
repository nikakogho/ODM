"""Force-only evaluation, preserving the derivative reference's arithmetic."""
import numpy as np
from numba import njit
from simulation.scripts import r13_penalty_jacobian_probe as g


@njit(cache=False)
def evaluate(old,delta,spin_delta,reference,stiffness,radius,mu,epsilon,timestep):
    mid=old+.5*delta; spin=spin_delta/timestep
    force=np.zeros_like(old); torque=0.; heat=0.
    identity=np.eye(3); R=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,0.]])
    for i in range(len(reference)):
        dx=mid[i+1,0]-mid[i,0]; dy=mid[i+1,1]-mid[i,1]
        denominator=dx*dx+dy*dy
        t=.5 if denominator<1e-28 else min(1.,max(0.,-(mid[i,0]*dx+mid[i,1]*dy)/denominator))
        rx=mid[i,0]+t*dx; ry=mid[i,1]+t*dy; rho=np.sqrt(rx*rx+ry*ry)
        k=stiffness*reference[i]; N=k*max(0.,radius-rho)
        if N<=0: continue
        w=np.array([1-t,t]); n=np.array([rx/rho,ry/rho,0.])
        p=w[0]*mid[i]+w[1]*mid[i+1]; arm=g.mv(R,p)
        vc=(w[0]*delta[i]+w[1]*delta[i+1])/timestep-spin*arm
        P=identity-g.outer(n,n); tangent=g.mv(P,vc); speed=np.sqrt(g.dot(tangent,tangent)+epsilon**2)
        f=-mu*N*tangent/speed; torque-=g.dot(arm,f); heat+=mu*N*g.dot(tangent,tangent)/speed*timestep
        for a in range(2): force[i+a]+=w[a]*f
    return force,torque,heat
