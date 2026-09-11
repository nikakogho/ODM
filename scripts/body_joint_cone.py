"""Passive soft swing cone, not anatomical limits or a hard constraint."""
from dataclasses import dataclass
import numpy as np
from scripts import articulated_body as body


@dataclass(frozen=True)
class Cone:
    segment: int
    parent_axis: tuple
    child_axis: tuple
    angle: float
    stiffness: float
    damping: float = 0.

    def __post_init__(self):
        if type(self.segment) is not int or self.segment<1:raise ValueError('Non-root joint index')
        for axis in (self.parent_axis,self.child_axis):
            if not isinstance(axis,tuple) or len(axis)!=3 or not np.all(np.isfinite(axis)) or abs(np.linalg.norm(axis)-1)>1e-12:raise ValueError('Explicit unit joint axes')
        if type(self.angle) not in (int,float) or not np.isfinite(self.angle) or not 0<self.angle<np.pi:raise ValueError('Cone angle in (0,pi) radians')
        for value in (self.stiffness,self.damping):
            if type(value) not in (int,float) or not np.isfinite(value) or value<0:raise ValueError('Finite nonnegative joint coefficient')


def evaluate(m,q,v,cone):
    if not isinstance(cone,Cone) or cone.segment>=len(m.segments):raise ValueError('Cone on an existing joint')
    body.validate(m,q,v);frames=body.frames(m,q);child=frames[cone.segment];parent=frames[m.segments[cone.segment].parent]
    a=parent[0]@np.asarray(cone.parent_axis);b=child[0]@np.asarray(cone.child_axis);cosine=float(a@b);extension=max(0.,np.cos(cone.angle)-cosine)
    if extension and cosine<-1+1e-10:raise ValueError('Antipodal joint swing has ambiguous restoring direction')
    # d(a.b) = (a x b).(omega_parent - omega_child).
    gradient=np.cross(a,b)@(child[1]-parent[1]);rate=float(gradient@v);elastic=cone.stiffness*extension
    load=max(0.,elastic+cone.damping*rate) if extension else 0.;heat=(load-elastic)*rate if extension else 0.
    return -load*gradient,float(heat),float(.5*cone.stiffness*extension**2),dict(angle=float(np.arccos(np.clip(cosine,-1,1))),excess_cosine=float(extension),active=bool(extension),generalized_load=float(load))
