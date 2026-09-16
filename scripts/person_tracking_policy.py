"""Exact-root-position controller for the centered supported person fixture.

The controller reduces cable + straps to a series spring for design only;
the plant retains the separate carrier, distributed cable and articulated body.
"""
from dataclasses import replace
import numpy as np
from scripts import rotating_motion_policy as drive_control,carrier_person_join as join


def build(m,y,required_output_torque,*,speed=.1,ramp=.2,stop_at=.3):
    y=np.asarray(y,dtype=float);join.evaluate(m,y)
    if not m.straps or m.routed_straps or m.contacts or m.joint_cones:
        raise ValueError('Straight supported straps only in this controller design')
    if np.any(y[3:6]) or np.any(y[m.drive_size+3:m.drive_size+m.person.size]):
        raise ValueError('Initially aligned carrier and person for this design')
    for strap in m.straps:
        a=y[:3]+np.array(strap.chassis_point)
        b,_=join.legacy.b.point(m.person,y[m.drive_size:m.drive_size+m.person.size],strap.segment,strap.body_point)
        if strap.segment!=0 or np.linalg.norm((a-b)[[0,2]])>1e-10 or a[1]<=b[1] or a[1]-b[1]<=strap.rest:
            raise ValueError('Initially taut vertical root straps')
    base=drive_control.build(m.drive,y[:m.drive_size],required_output_torque,speed=speed,ramp=ramp,stop_at=stop_at)
    stiffness=sum(s.stiffness for s in m.straps);damping=sum(s.damping for s in m.straps)
    if stiffness<=0 or damping<=0:raise ValueError('Positive aggregate strap compliance and damping')
    # Quasi-static series reduction: cable's compliance adds to strap compliance.
    # The small-signal damping term of the series equivalent is scaled likewise.
    cable_k=m.drive.mechanical.carrier.ea/y[6];effective_k=1/(1/stiffness+1/cable_k)
    p=replace(base.parameters,body_mass=float(sum(s.mass for s in m.person.segments)),
        winch_mass=base.parameters.winch_mass+base.parameters.body_mass,
        stiffness=float(effective_k),damping=float(damping*(effective_k/stiffness)**2))
    return replace(base,parameters=p,gain=tuple(map(float,drive_control.tracking.gain(p))),origin_height=float(y[m.drive_size+1]))


def command(policy,m,time,y):
    y=np.asarray(y,dtype=float)
    if y.shape!=(m.size,) or not np.all(np.isfinite(y)):
        raise ValueError('Complete finite person/drive state')
    # Explicit measurement adapter only: drive_control.command reads these two
    # slots as its controlled height/rate. No plant state is overwritten, and
    # no mass/force evaluation is performed on the synthetic observation vector.
    measured=y[:m.drive_size].copy()
    measured[1]=y[m.drive_size+1]
    measured[10]=y[m.drive_size+m.person.size+1]
    return drive_control.command(policy,m.drive,time,measured)
