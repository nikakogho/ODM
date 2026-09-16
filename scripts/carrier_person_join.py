"""Rotating ALE drive plus a separately owned articulated person and straps.

Reuses existing articulated joint/strap/contact laws. The nine-coordinate
carrier keeps its actual current, inventory and cable; old nodal cable dynamics
are never invoked. Instantaneous force join only, not a hybrid integrator.
"""
from dataclasses import dataclass
from types import SimpleNamespace
import numpy as np
from scripts import carrier_current_join as current,body_winding_join as legacy
from scripts.compiled_interval_backend import injected


@dataclass(frozen=True)
class Model:
    drive:current.Model
    person:legacy.b.Model
    straps:tuple=()
    routed_straps:tuple=()
    contacts:tuple=()
    joint_cones:tuple=()

    def __post_init__(self):
        if not isinstance(self.drive,current.Model):raise ValueError('Explicit rotating drive model')
        # Reuse the existing complete body/strap/shape consistency validator.
        legacy.Model(self.drive.mechanical.carrier,self.person,straps=self.straps,
            routed_straps=self.routed_straps,contacts=self.contacts,joint_cones=self.joint_cones)

    @property
    def drive_size(self):return 36+6*self.drive.mechanical.cells

    @property
    def size(self):return self.drive_size+2*self.person.size+1


def initial(m,*,drive_state=None,person_position=(0.,-.5,0.)):
    if not isinstance(person_position,tuple) or len(person_position)!=3 or not np.all(np.isfinite(person_position)):
        raise ValueError('Explicit finite person root position')
    y=current.initial(m.drive) if drive_state is None else np.asarray(drive_state,dtype=float)
    current.evaluate(m.drive,y)
    q=np.zeros(m.person.size);q[:3]=person_position
    return np.r_[y,q,np.zeros(m.person.size),0.]


def environment(m,drive_state,person_q,person_v):
    # Kinematic-only adapter: legacy environment's carrier attachment mapping
    # uses origin/rotation and the coordinate count, never old cable cells.
    # Its original Model validator has already checked every configured law.
    proxy=SimpleNamespace(mechanical=SimpleNamespace(size=9),person=m.person,
        size=9+m.person.size,straps=m.straps,routed_straps=m.routed_straps,
        contacts=m.contacts,joint_cones=m.joint_cones,cable_environment=None)
    q=np.r_[drive_state[:9],person_q];v=np.r_[drive_state[9:18],person_v]
    return legacy.environment(proxy,q,v)


def evaluate(m,state,duty=0.,caps=(0.,0.),*,connected=True,isolated=False,dump=False,gradient_parts=None):
    y=np.asarray(state,dtype=float);n=m.drive_size;p=m.person.size
    if y.shape!=(m.size,) or not np.all(np.isfinite(y)) or y[-1]<0:
        raise ValueError('Complete finite joined state and nonnegative body/strap heat')
    drive=y[:n];q=y[n:n+p];v=y[n+p:n+2*p];legacy.b.validate(m.person,q,v)
    force,heat,potential,loads,contacts,routes=environment(m,drive,q,v)
    applied=force[:9]
    original=current.cable
    def cable_evaluate(model,physical,*,drive=None,**kwargs):
        extra=applied+(np.zeros(9) if drive is None else np.asarray(drive))
        return original.evaluate(model,physical,drive=extra,**kwargs)
    cable=SimpleNamespace(**{**vars(original),'evaluate':cable_evaluate})
    # The strap force enters BEFORE Coulomb mode selection, so clutch/brake
    # reactions respond to the person's actual load rather than a post-hoc kick.
    driven=injected(current.evaluate,cable=cable)
    dy,row=driven(m.drive,drive,duty,caps,connected=connected,isolated=isolated,dump=dump,gradient_parts=gradient_parts)
    person=legacy.b.evaluate(m.person,q,v,force[9:])
    total_heat=heat+person['heat_rate']
    if total_heat < -1e-10:raise ValueError('Negative body/strap dissipation')
    derivative=np.r_[dy,v,person['acceleration'],max(0.,total_heat)]
    return derivative,dict(row,energy=float(row['energy']+person['energy']+potential),
        accounted=float(row['accounted']+person['energy']+potential+y[-1]),
        momentum=row['momentum']+person['momentum'],angular_momentum=row['angular_momentum']+person['angular_momentum'],
        total_mass=row['total_mass']+sum(s.mass for s in m.person.segments),
        strap_loads=loads,routed_straps=routes,contacts=contacts,
        carrier_strap_force=applied,person_strap_force=force[9:],body_strap_heat_rate=total_heat,
        drive_external_strap_power=float(applied@drive[9:18]),
        internal_port_balance=float(row['power_residual']-applied@drive[9:18]+person['power_balance']),
        scope='Instantaneous rotating cable/current plus independently owned articulated person and reciprocal existing straps. No joined hybrid trajectory or human qualification.')
