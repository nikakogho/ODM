"""Affine body-owned carriage mapping and exact reference-mass replacement.

The reference assembly inventory already owns the carriage mass at center0.
Add delta_mass/delta_potential, never another full copy of that mass. The
affine phase relation is a declared rigid mechanism; it is not a free actuator.
"""
import numpy as np
from numba.extending import register_jitable
from experiments import variational_winding as w


@register_jitable
def point(q,center0,slope,reference_length):
    center0=np.asarray(center0,dtype=q.dtype);slope=np.asarray(slope,dtype=q.dtype)
    r,j=w.rotation(q[3:6]);center=center0+slope*(q[6]-reference_length);arm=r@center
    mapping=np.zeros((3,len(q)),dtype=q.dtype);mapping[:,:3]=np.eye(3);mapping[:,3:6]=-w.skew(arm)@j;mapping[:,6]=r@slope
    return q[:3]+arm,mapping


@register_jitable
def delta_mass(q,center0,slope,reference_length,mass):
    _,B=point(q,center0,slope,reference_length);_,B0=point(q,center0,np.zeros(3),reference_length)
    return mass*(B.T@B-B0.T@B0)


@register_jitable
def delta_kinetic(q,v,center0,slope,reference_length,mass):
    v=np.asarray(v,dtype=q.dtype)
    _,B=point(q,center0,slope,reference_length);_,B0=point(q,center0,np.zeros(3),reference_length)
    actual=B@v;original=B0@v
    return .5*mass*(actual@actual-original@original)


@register_jitable
def delta_potential(q,center0,slope,reference_length,mass,gravity):
    gravity=np.asarray(gravity,dtype=q.dtype)
    actual,_=point(q,center0,slope,reference_length);original,_=point(q,center0,np.zeros(3),reference_length)
    return -mass*gravity@(actual-original)
