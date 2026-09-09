"""Evaluate the same invariant discrete gradient from explicit small increments.

Avoid recovering a tiny displacement by subtracting two rounded absolute
positions. This changes floating-point evaluation, not the potential law.
"""
import numpy as np
from numba import njit
from simulation.scripts.r13_discrete_gradient_contact import normal_gradient


@njit(cache=False)
def forces(old,delta,rest,ea,stiffness,radius):
    result=np.zeros_like(old)
    for i in range(len(rest)):
        before=old[i+1]-old[i]; change=delta[i+1]-delta[i]
        after=before+change
        l0=np.sqrt(np.dot(before,before)); l1=np.sqrt(np.dot(after,after))
        if l0+l1==0: raise ValueError('Collapsed material element')
        dl=np.dot(change,2*before+change)/(l0+l1)
        extension0=max(l0-rest[i],0.); extension1=max((l0-rest[i])+dl,0.)
        if dl==0: tension=ea/rest[i]*extension0
        elif extension0>0 and extension1>0: tension=.5*ea/rest[i]*(extension0+extension1)
        else: tension=.5*ea/rest[i]*(extension1**2-extension0**2)/dl
        axial=tension*(2*before+change)/(l0+l1)
        result[i]+=axial; result[i+1]-=axial
        a=old[i,:2]; b=old[i+1,:2]; da=delta[i,:2]; db=delta[i+1,:2]
        first=np.array([np.dot(a,a),np.dot(a,b),np.dot(b,b)])
        ds=np.array([np.dot(da,2*a+da),np.dot(da,b)+np.dot(db,a)+np.dot(da,db),np.dot(db,2*b+db)])
        gradient=normal_gradient(first,ds,stiffness*rest[i],radius)
        p=a+.5*da; q=b+.5*db
        result[i,:2]-=2*gradient[0]*p+gradient[1]*q
        result[i+1,:2]-=2*gradient[2]*q+gradient[1]*p
    return result
