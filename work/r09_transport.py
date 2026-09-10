"""Experimental centered transport comparison; no acceptance presumption."""
import numpy as np
from simulation.src.odm_sim import r10_planar_cable as base


def geometry_gradient(p,h,ea,scheme,u):
    gradient=np.diff(p,axis=0)/h
    middle=gradient[:-1] if u>=0 else gradient[1:]
    if scheme in ('centered','energy_centered'):middle=(gradient[:-1]+gradient[1:])/2
    if scheme=='energy_centered':
        lengths=np.linalg.norm(gradient,axis=1)
        magnitudes=ea*np.maximum(0.,lengths-1.)
        stresses=gradient*(magnitudes/lengths)[:,None]
        sums=stresses[:-1]+stresses[1:];denominator=magnitudes[:-1]+magnitudes[1:]
        active=denominator>0.
        middle[active]=sums[active]/denominator[active,None]+sums[active]/(2*ea)
    return np.vstack((gradient[0],middle,gradient[-1]))


def evaluate(m,state,wa,wb,end_forces,scheme):
    if scheme not in ('upwind','centered','energy_centered'):raise ValueError('Unknown transport scheme')
    row=base.evaluate(m,state,wa,wb,end_forces)
    if scheme=='upwind':return row
    n=m.cells;h=(state.b-state.a)/n;p=np.asarray(state.positions);v=np.asarray(state.velocities)
    w=np.linspace(wa,wb,n+1);faces=(w[:-1]+w[1:])/2
    donor=np.where(faces[:,None]>=0,v[1:],v[:-1]);central=(v[1:]+v[:-1])/2
    difference=np.zeros((n+2,3));difference[1:-1]=m.rho*faces[:,None]*(central-donor)
    masses=np.full(n+1,m.rho*h);masses[[0,-1]]/=2
    row['acceleration']+=np.diff(difference,axis=0)/masses[:,None]
    row['position_rate']=v+w[:,None]*geometry_gradient(p,h,m.ea,scheme,-wa)
    return row
