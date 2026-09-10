"""Explicit rigid ellipsoid against a stationary plane, with passive penalty.

The area is a declared load-reporting area, not a Hertz/tissue-contact solver.
No anatomical pressure tolerance or injury prediction is implied.
"""
from dataclasses import dataclass
import numpy as np
from scripts import articulated_body as b
from experiments.variational_winding import skew


@dataclass(frozen=True)
class Contact:
    segment: int
    radii: tuple
    normal: tuple
    offset: float
    stiffness: float
    damping: float
    reporting_area: float

    def __post_init__(self):
        if type(self.segment) is not int or self.segment<0:raise ValueError('Explicit segment index')
        for vector in (self.radii,self.normal):
            if not isinstance(vector,tuple) or len(vector)!=3 or not np.all(np.isfinite(vector)):raise ValueError('Finite shape and plane vectors')
        if min(self.radii)<=0 or abs(np.linalg.norm(self.normal)-1)>1e-12:raise ValueError('Positive radii and unit wall normal')
        for value in (self.offset,self.stiffness,self.damping,self.reporting_area):
            if type(value) not in (int,float) or not np.isfinite(value):raise ValueError('Finite typed contact parameters')
        if self.stiffness<=0 or self.damping<0 or self.reporting_area<=0:raise ValueError('Physical penalty and declared reporting area')


def evaluate(m,q,v,p):
    if p.segment>=len(m.segments):raise ValueError('Contact segment absent')
    b.validate(m,q,v);r,omega,center,velocity=b.frames(m,q)[p.segment];normal=np.asarray(p.normal);radii=np.asarray(p.radii)
    local_normal=r.T@normal;support=float(np.linalg.norm(radii*local_normal));local=-radii*radii*local_normal/support;arm=r@local
    point=center+arm;mapping=velocity-skew(arm)@omega;gap=float(normal@center-p.offset-support);rate=float(normal@mapping@v)
    penetration=max(0.,-gap);elastic=p.stiffness*penetration;load=max(0.,elastic-p.damping*rate) if penetration>0 else 0.
    heat=(load-elastic)*(-rate) if penetration>0 else 0.;force=mapping.T@(load*normal)
    return dict(force=force,heat=float(heat),potential=.5*p.stiffness*penetration**2,gap=gap,load=load,
                point=point,wall_reaction=-load*normal,reporting_pressure=load/p.reporting_area)
