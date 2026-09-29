"""Owned rotating-body contribution of one partial single-layer rope helix.

Only the carrier/paid-length seven-coordinate block is involved. These are
kinetic/potential contributions, not a separate integrator. Drum metal and
guide/carriage are deliberately excluded to preserve separate inventory owners.
"""
import numpy as np
from numba.extending import register_jitable
from experiments import variational_winding as w
from scripts import n09_helix_storage as helix


@register_jitable
def geometry(q,total,radius,pitch,start,axis,radial,center):
    axis=np.asarray(axis,dtype=q.dtype);radial=np.asarray(radial,dtype=q.dtype);center=np.asarray(center,dtype=q.dtype)
    rotation,j=w.rotation(q[3:6]);basis=np.column_stack((radial,np.cross(axis,radial),axis));world=rotation@basis
    S=total-q[6];first,Q=helix.moments(radius,pitch,start,S,0.)
    first=world@first;Q=world@Q@world.T;rh=np.sqrt(radius*radius+(pitch/(2*np.pi))**2)
    arm=rotation@center;V=np.zeros((3,7),dtype=q.dtype);V[:,:3]=np.eye(3);V[:,3:6]=-w.skew(arm)@j
    W=np.zeros((3,7),dtype=q.dtype);W[:,3:6]=j;W[:,6]=rotation@axis/rh
    return S,first,Q,V,W,q[:3]+arm


@register_jitable
def mass(q,total,radius,pitch,start,axis,radial,center,density):
    S,first,Q,V,W,_=geometry(q,total,radius,pitch,start,axis,radial,center)
    I=np.trace(Q)*np.eye(3)-Q;A=w.skew(first)
    return density*(S*V.T@V-V.T@A@W+W.T@A@V+W.T@I@W)


@register_jitable
def kinetic(q,v,total,radius,pitch,start,axis,radial,center,density):
    v=np.asarray(v,dtype=q.dtype)
    S,first,Q,V,W,_=geometry(q,total,radius,pitch,start,axis,radial,center)
    return density*helix.energy(S,first,Q,V@v[:7],W@v[:7])


@register_jitable
def potential(q,total,radius,pitch,start,axis,radial,center,density,gravity):
    gravity=np.asarray(gravity,dtype=q.dtype)
    S,first,_,_,_,c=geometry(q,total,radius,pitch,start,axis,radial,center)
    return -density*gravity@(S*c+first)
