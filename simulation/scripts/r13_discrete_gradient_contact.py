"""Experimental invariant discrete gradient for spring/cylinder potentials.

The cylinder is fixed, infinite, and aligned with z. Normal potential uses
planar Gram invariants; its discrete gradient preserves axial torque exactly
up to roundoff. No friction, endpoints, self-contact or material transport.
"""
import numpy as np
from numba import njit


@njit(cache=False)
def normal_value(s,k,radius):
    denominator=s[0]-2*s[1]+s[2]
    weight=0. if denominator<=0 else min(1.,max(0.,(s[0]-s[1])/denominator))
    coefficients=np.array([(1-weight)**2,2*weight*(1-weight),weight**2])
    rho2=max(0.,np.dot(coefficients,s)); rho=np.sqrt(rho2); penetration=max(radius-rho,0.)
    if rho==0: raise ValueError('Cylinder-center singularity is outside the model domain')
    return .5*k*penetration**2,-k*penetration/(2*rho)*coefficients


@njit(cache=False)
def forces(old,new,rest,ea,stiffness,radius):
    result=np.zeros_like(old)
    for i in range(len(rest)):
        before=old[i+1]-old[i]; after=new[i+1]-new[i]
        l0=np.sqrt(np.dot(before,before)); l1=np.sqrt(np.dot(after,after))
        extension0=max(l0-rest[i],0.); extension1=max(l1-rest[i],0.)
        if l0+l1==0: raise ValueError('Collapsed material element')
        if l1==l0: tension=ea/rest[i]*extension0
        elif extension0>0 and extension1>0: tension=.5*ea/rest[i]*(extension0+extension1)
        else: tension=.5*ea/rest[i]*(extension1**2-extension0**2)/(l1-l0)
        axial=tension*(before+after)/(l0+l1)
        result[i]+=axial; result[i+1]-=axial
        a=old[i,:2]; b=old[i+1,:2]; c=new[i,:2]; d=new[i+1,:2]
        first=np.array([np.dot(a,a),np.dot(a,b),np.dot(b,b)])
        last=np.array([np.dot(c,c),np.dot(c,d),np.dot(d,d)])
        delta=last-first; mid=.5*(first+last)
        U0,_=normal_value(first,stiffness*rest[i],radius)
        U1,_=normal_value(last,stiffness*rest[i],radius)
        _,gradient=normal_value(mid,stiffness*rest[i],radius)
        square=np.dot(delta,delta)
        if square>0: gradient+=((U1-U0-np.dot(gradient,delta))/square)*delta
        p=.5*(a+c); q=.5*(b+d)
        result[i,:2]-=2*gradient[0]*p+gradient[1]*q
        result[i+1,:2]-=2*gradient[2]*q+gradient[1]*p
    return result
