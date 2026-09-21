"""Finite linear receiver restraint on the existing free terminal mass.

The receiver is attached to an immovable world support by three orthogonal
spring/damper axes. No new connector mass, capture, retention failure, friction
or substrate fracture is implied. A free hook is required, not an ideal anchor.
"""
from dataclasses import dataclass
import numpy as np
from scripts import carrier_person_join as person


@dataclass(frozen=True)
class Model:
    base:person.Model
    anchor:tuple
    stiffness:tuple=(1e5,1e5,1e5)
    damping:tuple=(10.,10.,10.)

    def __post_init__(self):
        if not isinstance(self.base,person.Model) or self.base.drive.mechanical.fixed_hook is not None:
            raise ValueError('Explicit person model with a free terminal mass')
        for name in ('anchor','stiffness','damping'):
            value=getattr(self,name)
            if not isinstance(value,tuple) or len(value)!=3 or any(type(x) not in (int,float) or not np.isfinite(x) for x in value):raise ValueError('Three finite explicitly owned receiver axes')
        if min(self.stiffness)<=0 or min(self.damping)<0:raise ValueError('Positive receiver stiffness and nonnegative damping')

    @property
    def size(self):return self.base.size+1


def receiver(model,state):
    y=np.asarray(state,dtype=float)
    if y.shape!=(model.size,) or not np.all(np.isfinite(y)) or y[-1]<0:raise ValueError('Complete receiver state and nonnegative receiver heat')
    displacement=y[18:21]-model.anchor;velocity=y[21:24]
    force=-np.array(model.stiffness)*displacement-np.array(model.damping)*velocity
    potential=.5*float(np.array(model.stiffness)@displacement**2)
    heat=float(np.array(model.damping)@velocity**2)
    rate=float((np.array(model.stiffness)*displacement)@velocity)
    return force,potential,heat,rate


def evaluator(base=person.evaluate):
    def evaluate(model,state,duty=0.,caps=(0.,0.),**kwargs):
        y=np.asarray(state,dtype=float);force,potential,heat,rate=receiver(model,y)
        derivative,row=base(model.base,y[:-1],duty,caps,**kwargs)
        derivative=derivative.copy();derivative[21:24]+=force/model.base.drive.mechanical.carrier.hook_mass
        return np.r_[derivative,heat],dict(row,energy=row['energy']+potential,accounted=row['accounted']+potential+y[-1],
            receiver_force=force,receiver_reaction=-force,receiver_potential=potential,receiver_heat_rate=heat,
            receiver_power_balance=float(force@y[21:24]+rate+heat),
            scope='Free terminal mass with finite fixed-world linear receiver restraint; no capture, retention failure or substrate qualification')
    return evaluate


evaluate=evaluator()
