"""Continuous regularized contact with analytic position/velocity derivatives."""
import numpy as np
from numba import njit
from simulation.scripts import r13_penalty_jacobian_probe as g


@njit(cache=False)
def values(x,v,omega,rest,stiffness,radius,mu,epsilon):
    force=np.zeros_like(x); torque=0.; heat=0.; identity=np.eye(3)
    R=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,0.]])
    for i in range(len(rest)):
        w,n,_,_,N,_=g.geometry(x[i],x[i+1],rest[i],stiffness,radius)
        if N<=0: continue
        p=w[0]*x[i]+w[1]*x[i+1]; arm=g.mv(R,p)
        relative=w[0]*v[i]+w[1]*v[i+1]-omega*arm
        P=identity-g.outer(n,n); tangent=g.mv(P,relative)
        speed=np.sqrt(g.dot(tangent,tangent)+epsilon**2)
        f=-mu*N*tangent/speed; torque-=g.dot(arm,f); heat-=g.dot(f,tangent)
        for a in range(2): force[i+a]+=w[a]*f
    return force,torque,heat


@njit(cache=False)
def evaluate(x,v,omega,rest,stiffness,radius,mu,epsilon):
    size=x.size; force=np.zeros_like(x); torque=0.; heat=0.
    bx=np.zeros((11,size)); bv=np.zeros((11,size)); column=np.zeros(size)
    tx=np.zeros(size); tv=np.zeros(size); tw=0.; hx=np.zeros(size); hv=np.zeros(size); hw=0.
    identity=np.eye(3); R=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,0.]])
    for i in range(len(rest)):
        w,n,dweight,dnormal,N,k=g.geometry(x[i],x[i+1],rest[i],stiffness,radius)
        if N<=0: continue
        p=w[0]*x[i]+w[1]*x[i+1]; arm=g.mv(R,p)
        relative=w[0]*v[i]+w[1]*v[i+1]-omega*arm
        P=identity-g.outer(n,n); tangent=g.mv(P,relative)
        speed=np.sqrt(g.dot(tangent,tangent)+epsilon**2)
        f=-mu*N*tangent/speed; torque-=g.dot(arm,f); heat-=g.dot(f,tangent)
        S=identity/speed-g.outer(tangent,tangent)/speed**3
        dfw=mu*N*g.mv(S,g.mv(P,arm)); tw-=g.dot(arm,dfw)
        hw+=-g.dot(dfw,tangent)+g.dot(f,g.mv(P,arm))
        for a in range(2):
            force[i+a]+=w[a]*f; column[3*(i+a):3*(i+a)+3]+=w[a]*dfw
        for b in range(2):
            dp=w[b]*identity+g.outer(x[i+1]-x[i],dweight[b]); darm=g.mm(R,dp)
            drelative=g.outer(v[i+1]-v[i],dweight[b])-omega*darm
            dvt=g.mm(P,drelative)-g.mm(g.outer(n,relative),dnormal[b])-g.dot(relative,n)*dnormal[b]
            dN=-k*w[b]*n
            dfx=-mu*(g.outer(tangent/speed,dN)+N*g.mm(S,dvt))
            dvtv=w[b]*P; dfv=-mu*N*g.mm(S,dvtv)
            sl=slice(3*(i+b),3*(i+b)+3)
            tx[sl]+=-g.mv(darm.T,f)-g.mv(dfx.T,arm); tv[sl]+=-g.mv(dfv.T,arm)
            hx[sl]+=-g.mv(dfx.T,tangent)-g.mv(dvt.T,f)
            hv[sl]+=-g.mv(dfv.T,tangent)-g.mv(dvtv.T,f)
            for a in range(2):
                sign=-1. if a==0 else 1.
                g.add_block(bx,i,a,b,w[a]*dfx+sign*g.outer(f,dweight[b]))
                g.add_block(bv,i,a,b,w[a]*dfv)
    return force,torque,heat,bx,bv,column,tx,tv,tw,hx,hv,hw
