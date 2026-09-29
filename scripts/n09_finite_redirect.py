"""Exact circular centreline fillet replacing an ideal point redirect.

Geometry/static work only. Radius is rope-centreline bend radius, not sheave
outside radius or a rope rating. The derived centre/axis generally both move;
calling this a straight-rail levelwinder without realizing that motion is invalid.
"""
import math
import numpy as np


def fillet(vertex,incoming,outgoing,radius,incoming_length,outgoing_length):
    V=np.asarray(vertex,float);a=np.asarray(incoming,float);b=np.asarray(outgoing,float)
    if any(x.shape!=(3,) or not np.all(np.isfinite(x)) for x in (V,a,b)):raise ValueError('Finite 3D geometry required')
    if any(abs(np.linalg.norm(x)-1)>1e-12 for x in (a,b)):raise ValueError('Unit ray directions required')
    if any(not math.isfinite(x) or x<=0 for x in (radius,incoming_length,outgoing_length)):raise ValueError('Positive finite dimensions required')
    turn=math.acos(float(np.clip(a@b,-1.,1.)));cross=np.cross(a,b);sine=np.linalg.norm(cross)
    if sine<1e-9:raise ValueError('Nondegenerate turn plane required')
    axis=cross/sine;trim=radius*math.tan(turn/2)
    if trim>=min(incoming_length,outgoing_length):raise ValueError('Finite sheave does not fit the available spans')
    entry=V-trim*a;exit=V+trim*b;center=entry+radius*np.cross(axis,a);arc=radius*turn
    return dict(center=center,axis=axis,entry=entry,exit=exit,turn_rad=turn,trim_m=trim,arc_m=arc,
        path_length_m=incoming_length+outgoing_length-2*trim+arc,
        guide_force_per_tension=b-a)


def winding(route,S,radius=.0285,tension=1.):
    """One finite redirect in the provisional single-layer route."""
    row=route.from_wound(S,tension);P=np.array(row['pickup_m']);V=np.array(row['guide_m']);O=np.array(row['outlet_m'])
    incoming=V-P;outgoing=O-V
    f=fillet(V,incoming/np.linalg.norm(incoming),outgoing/np.linalg.norm(outgoing),radius,np.linalg.norm(incoming),np.linalg.norm(outgoing))
    return dict(**f,wound_m=S,external_m=route.total_rope-S-f['path_length_m'],
        bare_drum_torque_Nm=row['bare_drum_torque_Nm'],guide_force_N=tension*f['guide_force_per_tension'],
        pickup=P,vertex=V,outlet=O)


def work_check(route,S,radius=.0285,tension=1.,difference=1e-5):
    row=winding(route,S,radius,tension);lo=winding(route,S-difference,radius,tension);hi=winding(route,S+difference,radius,tension)
    center_derivative=(hi['center']-lo['center'])/(2*difference)
    external_derivative=(hi['external_m']-lo['external_m'])/(2*difference)
    carriage=-route.helix_radius*float(row['guide_force_N']@center_derivative)
    radius_work=-route.helix_radius*external_derivative
    return dict(total_torque_Nm=row['bare_drum_torque_Nm']+carriage,carriage_torque_Nm=carriage,
        effective_radius_m=radius_work,virtual_work_residual_Nm=row['bare_drum_torque_Nm']+carriage-tension*radius_work,
        center_derivative=center_derivative,axis_derivative=(hi['axis']-lo['axis'])/(2*difference))
