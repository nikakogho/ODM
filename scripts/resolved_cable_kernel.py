"""Compiled fixed-material force kernel; checked against the independent nodal evaluator."""
import numpy as np
from numba import njit


@njit(cache=True)
def rhs(z,masses,h,ea,gravity,external):
    n=len(masses)-1;size=3*(n+1);out=np.zeros(2*size+4)
    force=np.zeros((n+1,3))
    for i in range(n+1):
        for j in range(3):
            out[3*i+j]=z[size+3*i+j]
            force[i,j]=masses[i]*gravity[j]
    for i in range(n):
        edge=z[3*(i+1):3*(i+2)]-z[3*i:3*(i+1)]
        length=np.sqrt(np.dot(edge,edge))
        if length<=1e-12:raise ValueError('Collapsed cable segment')
        tension=ea*max(0.,length/h-1.)
        for j in range(3):
            f=tension*edge[j]/length;force[i,j]+=f;force[i+1,j]-=f
    for j in range(3):force[0,j]+=external[0,j];force[n,j]+=external[1,j]
    for i in range(n+1):
        for j in range(3):out[size+3*i+j]=force[i,j]/masses[i]
        physical=masses[i]*gravity.copy()
        if i==0:physical+=external[0]
        if i==n:physical+=external[1]
        out[-3:]+=np.cross(z[3*i:3*i+3],physical)
    out[-4]=np.dot(external[0],z[size:size+3])+np.dot(external[1],z[2*size-3:2*size])
    return out
