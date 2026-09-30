"""Owned finite-mass swivel correction to an inventoried phased rigid body.

The reference inventory already contains this mass/tensor, and the carriage
already supplies its reference translation. Replace those contributions by
the yawed ones, not an extra copy. Axial sheave spin is owned separately.
"""
import numpy as np
from numba.extending import register_jitable
from experiments import variational_winding as w


@register_jitable
def frame(m,q):
    a=np.asarray(m.swivel_axis,dtype=q.dtype)
    Q,_=w.rotation(a*q[m.swivel_index])
    return Q,a


@register_jitable
def local_point(m,q,center):
    Q,a=frame(m,q);pivot=np.asarray(m.swivel_pivot,dtype=q.dtype)
    arm=Q@(np.asarray(center,dtype=q.dtype)-pivot)
    translation=np.asarray(m.carriage_slope,dtype=q.dtype)*(q[6]-m.carriage_reference_length)
    return pivot+arm+translation,np.cross(a,arm)


@register_jitable
def delta_mass(m,q):
    R,J=w.rotation(q[3:6]);Q,a=frame(m,q);local,yaw=local_point(m,q,m.swivel_center)
    old=np.asarray(m.swivel_center,dtype=q.dtype)+np.asarray(m.carriage_slope,dtype=q.dtype)*(q[6]-m.carriage_reference_length)
    B=np.zeros((3,m.size),dtype=q.dtype);B[:,:3]=np.eye(3);B[:,3:6]=-w.skew(R@local)@J;B[:,6]=R@np.asarray(m.carriage_slope,dtype=q.dtype);B[:,m.swivel_index]=R@yaw
    B0=B.copy();B0[:,3:6]=-w.skew(R@old)@J;B0[:,m.swivel_index]=0.
    H=np.zeros((3,m.size),dtype=q.dtype);H[:,3:6]=J;H[:,m.swivel_index]=R@a
    H0=H.copy();H0[:,m.swivel_index]=0.
    I=np.asarray(m.swivel_inertia,dtype=q.dtype).reshape((3,3));actual=R@Q@I@Q.T@R.T;original=R@I@R.T
    return m.swivel_mass*(B.T@B-B0.T@B0)+H.T@actual@H-H0.T@original@H0


@register_jitable
def delta_kinetic(m,q,v):
    R,J=w.rotation(q[3:6]);Q,a=frame(m,q);local,yaw=local_point(m,q,m.swivel_center)
    old=np.asarray(m.swivel_center,dtype=q.dtype)+np.asarray(m.carriage_slope,dtype=q.dtype)*(q[6]-m.carriage_reference_length)
    omega=J@v[3:6];slide=R@np.asarray(m.carriage_slope,dtype=q.dtype)*v[6]
    actual=v[:3]+np.cross(omega,R@local)+slide+R@yaw*v[m.swivel_index]
    original=v[:3]+np.cross(omega,R@old)+slide
    local_new=Q.T@R.T@(omega+R@a*v[m.swivel_index]);local_old=R.T@omega
    I=np.asarray(m.swivel_inertia,dtype=q.dtype).reshape((3,3))
    return .5*m.swivel_mass*(actual@actual-original@original)+.5*(local_new@I@local_new-local_old@I@local_old)


@register_jitable
def delta_potential(m,q):
    R,_=w.rotation(q[3:6]);Q,_=frame(m,q)
    arm=np.asarray(m.swivel_center,dtype=q.dtype)-np.asarray(m.swivel_pivot,dtype=q.dtype)
    return -m.swivel_mass*np.asarray(m.gravity,dtype=q.dtype)@(R@(Q@arm-arm))


@register_jitable
def spin_axis(m,q):
    axis=np.asarray(m.guide_axis,dtype=q.dtype)
    if m.swivel_mass:
        Q,_=frame(m,q);axis=Q@axis
    return axis
