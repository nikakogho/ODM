"""Power-consistent regularized friction and bordered derivatives, fixed axis."""
import numpy as np
from numba import njit
from simulation.scripts import r13_penalty_jacobian_probe as g


@njit(cache=False)
def evaluate(old,delta,spin_delta,reference,stiffness,radius,mu,epsilon,timestep):
    mid=old+.5*delta; spin=spin_delta/timestep
    force=np.zeros_like(old); torque=0.; heat=0.; band=np.zeros((11,old.size)); column=np.zeros(old.size); row=np.zeros(old.size); corner=0.
    identity=np.eye(3); R=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,0.]])
    for i in range(len(reference)):
        w,n,dt,dn,N,k=g.geometry(mid[i],mid[i+1],reference[i],stiffness,radius)
        if N<=0: continue
        p=w[0]*mid[i]+w[1]*mid[i+1]; arm=g.mv(R,p)
        vc=(w[0]*delta[i]+w[1]*delta[i+1])/timestep-spin*arm
        P=identity-g.outer(n,n); tangent=g.mv(P,vc); speed=np.sqrt(g.dot(tangent,tangent)+epsilon**2)
        f=-mu*N*tangent/speed; torque-=g.dot(arm,f); heat+=mu*N*g.dot(tangent,tangent)/speed*timestep
        direction=identity/speed-g.outer(tangent,tangent)/speed**3
        dfspin=mu*N*g.mv(direction,g.mv(P,arm))/timestep
        corner-=g.dot(arm,dfspin)
        for a in range(2):
            force[i+a]+=w[a]*f; column[3*(i+a):3*(i+a)+3]+=w[a]*dfspin
        for b in range(2):
            dnormal=.5*dn[b]
            dp=.5*(w[b]*identity+g.outer(mid[i+1]-mid[i],dt[b])); darm=g.mm(R,dp)
            dvc=w[b]/timestep*identity+.5*g.outer((delta[i+1]-delta[i])/timestep,dt[b])-spin*darm
            dvt=g.mm(P,dvc)-g.mm(g.outer(n,vc),dnormal)-g.dot(vc,n)*dnormal
            dN=-.5*k*w[b]*n
            df=-mu*(g.outer(tangent/speed,dN)+N*g.mm(direction,dvt))
            row[3*(i+b):3*(i+b)+3]+=-g.mv(darm.T,f)-g.mv(df.T,arm)
            for a in range(2):
                sign=-1. if a==0 else 1.
                block=w[a]*df+.5*sign*g.outer(f,dt[b])
                g.add_block(band,i,a,b,block)
    return force,torque,heat,band,column,row,corner
