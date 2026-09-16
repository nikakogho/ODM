"""Exact-state continuous control design for a centered rotating carrier.

The spring/damper plant is a controller design approximation, not a replacement
for cable forces. No sensor, actuator-delay, thermal or safety qualification.
"""
from dataclasses import dataclass
import numpy as np
from scripts import body_motion_controller as tracking,carrier_current_join as current


@dataclass(frozen=True)
class Policy:
    parameters:tracking.Parameters
    gain:tuple
    support_force:float
    origin_paid:float
    origin_height:float
    stop_at:float=.3
    current_limit:float=100.

    def __post_init__(self):
        if not isinstance(self.parameters,tracking.Parameters) or len(self.gain)!=4 or not np.all(np.isfinite(self.gain)):
            raise ValueError('Explicit tracking model and finite four-state gain')
        if any(type(v) not in (int,float) or not np.isfinite(v) for v in (self.support_force,self.origin_paid,self.origin_height,self.stop_at,self.current_limit)) or self.support_force<=0 or self.origin_paid<=0 or self.stop_at<self.parameters.ramp or not 0<self.current_limit<=100:
            raise ValueError('Finite tracking origin, supported load and at most 100 A command')


def build(m,y,required_output_torque,*,speed=.1,ramp=.2,stop_at=.3,current_limit=100.,design_damping=100.):
    current.evaluate(m,y,0.)
    if m.mechanical.fixed_hook is None or m.mechanical.carrier.outlet!=(0.,0.,0.):
        raise ValueError('Centered ideal-anchor control design only')
    body=m.mechanical.carrier;radius=current.cable.carrier.geometry(body,y[6])[0]
    # Fixed orientation design approximation, with both relative rotors
    # reflected through the actual ratio. Full nonlinear plant remains free.
    direction=np.zeros(9);direction[6]=1.;direction[7]=m.gear.ratio/radius;direction[8]=1/radius
    winch=float(direction@current.cable.carrier.mass(body,y[:9])@direction)
    mass=body.dry_mass+body.density*(body.total_length-.5*y[6])
    p=tracking.Parameters(float(mass),winch,float(body.ea/y[6]),float(design_damping),ramp=ramp,speed=speed)
    return Policy(p,tuple(map(float,tracking.gain(p))),float(-required_output_torque/radius),float(y[6]),float(y[1]),stop_at,current_limit)


def command(policy,m,time,y):
    size=24+6*m.mechanical.cells;y=np.asarray(y,dtype=float)
    if y.shape!=(size+12,) or not np.all(np.isfinite(y)) or y[size+1]<=0:
        raise ValueError('Finite full measured state and positive bus voltage')
    c=m.gear.circuit;n=m.gear.ratio;radius=current.cable.carrier.geometry(m.mechanical.carrier,y[6])[0]
    observed=np.array([policy.origin_paid-y[6],-y[15],y[1]-policy.origin_height,y[10]])
    force,target=tracking.command(policy.parameters,np.array(policy.gain),time,observed,stop_at=policy.stop_at)
    raw=-radius*(policy.support_force+force)/(n*c.kt)
    damper=max(0.,2*.8*np.sqrt(c.inertia*m.gear.mesh_stiffness/n**2)-c.viscous-m.gear.mesh_damping/n**2)
    raw-=damper*(y[16]-n*y[17])/c.kt
    target_current=float(np.clip(raw,-policy.current_limit,policy.current_limit))
    voltage=(c.motor_resistance+c.esc_resistance)*target_current+c.kt*y[16]+.1*(target_current-y[size])
    duty=float(np.clip(voltage/y[size+1],-1.,1.))
    return dict(duty=duty,target_current=target_current,unclipped_target_current=float(raw),reference_height=policy.origin_height+float(target[2]),reference_speed=float(target[3]))
