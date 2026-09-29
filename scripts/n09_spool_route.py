"""Exact instantaneous straight tangents from a cylindrical winding to a guide.

Geometric/static screening, NOT a dynamic level-winder, winding law, rope rating,
or proof that a rope will lay itself correctly. Radius is rope-centreline radius.
The axial pickup coordinate is independently swept, not guessed from inventory.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Tangent:
    pickup: tuple
    direction: tuple
    span: float
    fleet_rad: float
    torque_per_tension: float


def tangent(center,axis,radius,axial,guide,branch=1):
    c=np.asarray(center,float);a=np.asarray(axis,float);g=np.asarray(guide,float)
    if any(x.shape!=(3,) or not np.all(np.isfinite(x)) for x in (c,a,g)):raise ValueError('Finite spatial inputs required')
    if abs(np.linalg.norm(a)-1)>1e-12 or not np.isfinite(radius) or radius<=0 or not np.isfinite(axial):raise ValueError('Unit axis and positive radius required')
    if branch not in (-1,1):raise ValueError('Explicit tangent branch required')
    h=g-c;radial=h-(h@a)*a;distance=np.linalg.norm(radial)
    if distance<=radius:raise ValueError('Guide must be strictly outside the winding cylinder')
    radial/=distance;side=np.cross(a,radial)
    arm=(radius**2/distance)*radial+branch*radius*np.sqrt(1-(radius/distance)**2)*side
    p=c+axial*a+arm;delta=g-p;length=np.linalg.norm(delta);direction=delta/length
    fleet=float(np.arcsin(np.clip(direction@a,-1.,1.)))
    torque=float(np.cross(arm,direction)@a)
    return Tangent(tuple(p),tuple(direction),float(length),fleet,torque)


def reaction(result,tension,downstream_direction):
    """Guide's rope reaction for an ideal frictionless equal-tension redirect.

Both directions are in one frame: incoming points pickup->guide, downstream
points guide->next point. This is force ON the guide; axle drive/drag excluded.
"""
    d=np.asarray(downstream_direction,float)
    if d.shape!=(3,) or not np.all(np.isfinite(d)) or abs(np.linalg.norm(d)-1)>1e-12:raise ValueError('Unit downstream direction required')
    if not np.isfinite(tension) or tension<0:raise ValueError('Nonnegative tension required')
    return tension*(d-np.asarray(result.direction))


def sweep(center,axis,radii,axials,guide,tension):
    rows=[]
    for r in radii:
        for x in axials:
            t=tangent(center,axis,float(r),float(x),guide)
            # This is the axial torque error of a zero-fleet TR assumption;
            # it is NOT a general endpoint load/trajectory error bound.
            ratio=abs(t.torque_per_tension)/r
            rows.append(dict(radius_m=float(r),axial_m=float(x),pickup_m=t.pickup,
                direction=t.direction,span_m=t.span,fleet_deg=np.degrees(t.fleet_rad),
                torque_Nm=tension*t.torque_per_tension,
                zero_fleet_torque_overestimate_Nm=tension*r*(1-ratio)))
    if not rows:raise ValueError('Nonempty explicit sweep required')
    return dict(rows=rows,max_abs_fleet_deg=max(abs(x['fleet_deg']) for x in rows),
        span_range_m=[min(x['span_m'] for x in rows),max(x['span_m'] for x in rows)],
        max_zero_fleet_torque_overestimate_Nm=max(x['zero_fleet_torque_overestimate_Nm'] for x in rows))
