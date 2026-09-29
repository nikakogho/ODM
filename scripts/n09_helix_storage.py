"""Exact material moments of a single helical layer, ready for owned dynamics.

Local axes are radial cosine, radial sine, winding axis. Material coordinate
sigma runs from the fixed termination (0) to the takeoff (wound). The takeoff
azimuth is fixed; changing wound material rotates the retained material, not
its axial coordinates. Values are per unit rope linear density.
No annular or uniform-width averaging is used.
"""
import numpy as np
from numba.extending import register_jitable


@register_jitable
def moments(radius,pitch,axial_start,wound,end_angle):
    k=pitch/(2*np.pi);rh=np.sqrt(radius*radius+k*k);a=k/rh
    lo=end_angle-wound/rh;hi=end_angle
    C=rh*(np.sin(hi)-np.sin(lo));S=rh*(np.cos(lo)-np.cos(hi))
    C2=.5*wound+.25*rh*(np.sin(2*hi)-np.sin(2*lo));S2=wound-C2
    CS=.25*rh*(np.cos(2*lo)-np.cos(2*hi))
    sigmaC=rh*wound*np.sin(hi)+rh*rh*(np.cos(hi)-np.cos(lo))
    sigmaS=-rh*wound*np.cos(hi)+rh*rh*(np.sin(hi)-np.sin(lo))
    first=np.empty(3,dtype=np.asarray(wound*1.).dtype)
    first[0]=radius*C;first[1]=radius*S;first[2]=axial_start*wound+.5*a*wound*wound
    Q=np.empty((3,3),dtype=first.dtype)
    Q[0,0]=radius*radius*C2;Q[1,1]=radius*radius*S2;Q[0,1]=radius*radius*CS;Q[1,0]=Q[0,1]
    Q[0,2]=radius*(axial_start*C+a*sigmaC);Q[2,0]=Q[0,2]
    Q[1,2]=radius*(axial_start*S+a*sigmaS);Q[2,1]=Q[1,2]
    Q[2,2]=axial_start*axial_start*wound+axial_start*a*wound*wound+a*a*wound*wound*wound/3
    return first,Q


@register_jitable
def energy(wound,first,second,center_velocity,total_angular_velocity):
    V=center_velocity;W=total_angular_velocity
    return .5*wound*(V@V)+V@np.cross(W,first)+.5*(np.trace(second)*(W@W)-W@second@W)
