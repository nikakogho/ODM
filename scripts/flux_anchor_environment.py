"""Provisional pre-attached compliant point receiver, not capture/contact physics."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Environment:
    anchor:tuple=(0.,3.,0.)
    stiffness:float=100000.
    damping:float=100.

    def __post_init__(self):
        if not isinstance(self.anchor,tuple) or len(self.anchor)!=3 or any(type(v) not in (float,int) or not np.isfinite(v) for v in self.anchor):raise ValueError('Finite world receiver anchor')
        if type(self.stiffness) not in (int,float) or not np.isfinite(self.stiffness) or self.stiffness<=0 or type(self.damping) not in (int,float) or not np.isfinite(self.damping) or self.damping<0:raise ValueError('Positive stiffness and nonnegative physical damping')


def evaluate(environment,mechanical):
    if not isinstance(environment,Environment):raise ValueError('Explicit receiver environment')
    y=np.asarray(mechanical)
    if y.ndim!=1 or len(y)<14 or not np.all(np.isfinite(y)):raise ValueError('Complete finite mechanical coordinates')
    delta=y[8:11]-environment.anchor;velocity=y[11:14];force=-environment.stiffness*delta-environment.damping*velocity
    return dict(forces=np.vstack((np.zeros(3),force)),potential=float(.5*environment.stiffness*(delta@delta)),heat_rate=float(environment.damping*(velocity@velocity)),power=float(force@velocity),scope='Pre-attached linear point receiver; no capture, retention limit, geometry or substrate validation')
