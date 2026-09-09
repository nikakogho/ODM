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
def weight_at(s):
    denominator=s[0]-2*s[1]+s[2]
    return 0. if denominator<=0 else min(1.,max(0.,(s[0]-s[1])/denominator))


@njit(cache=False)
def normal_gradient(first,delta,k,radius):
    # Partition where the closest point enters/leaves the segment. On each
    # interval the squared-distance secant has an exact invariant gradient.
    cuts=np.zeros(4); cuts[1]=1.; count=2
    for a,b in ((0,1),(2,1)):
        base=first[a]-first[b]; slope=delta[a]-delta[b]
        if slope!=0:
            alpha=-base/slope
            if 0<alpha<1: cuts[count]=alpha; count+=1
    cuts=np.sort(cuts[:count]); gradient=np.zeros(3)
    for j in range(count-1):
        left=first+cuts[j]*delta; right=first+cuts[j+1]*delta
        t0=weight_at(left); t1=weight_at(right); mid=.5*(t0+t1); change=t1-t0
        g=np.array([(1-mid)**2,2*mid*(1-mid),mid**2])-.25*change**2*np.array([1.,-2.,1.])
        gradient+=(cuts[j+1]-cuts[j])*g
    t0=weight_at(first); coefficients=np.array([(1-t0)**2,2*t0*(1-t0),t0**2])
    h0=max(0.,np.dot(coefficients,first)); dh=np.dot(gradient,delta)
    rho0=np.sqrt(h0); rho1=np.sqrt(max(0.,h0+dh))
    if rho0+rho1==0: raise ValueError('Cylinder-center singularity')
    p0=max(radius-rho0,0.); p1=max(radius-rho0-dh/(rho0+rho1),0.)
    if p0>0 and p1>0: factor=-.5*k*(p0+p1)/(rho0+rho1)
    elif dh!=0: factor=.5*k*(p1*p1-p0*p0)/dh
    else: factor=0.
    return factor*gradient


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
        delta=np.array([np.dot(c-a,c+a),.5*(np.dot(c-a,b+d)+np.dot(d-b,a+c)),np.dot(d-b,d+b)])
        gradient=normal_gradient(first,delta,stiffness*rest[i],radius)
        p=.5*(a+c); q=.5*(b+d)
        result[i,:2]-=2*gradient[0]*p+gradient[1]*q
        result[i+1,:2]-=2*gradient[2]*q+gradient[1]*p
    return result
