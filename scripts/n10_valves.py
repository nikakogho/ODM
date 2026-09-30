"""Reduced two-valve lag and finite-bus pilot load, not a product rating.

Normally closed supply and normally open exhaust have mechanical return.
Opening fractions are massless first-order flow-area states. Electrical input
is exported as heat; spool/magnetic stored energy is not resolved. Time constants
are explicit sensitivity inputs, not interpreted catalogue switching times.
"""
from dataclasses import dataclass
import math
import numpy as np


@dataclass(frozen=True)
class Parameters:
    release_time_constant_s: float = .005
    return_time_constant_s: float = .010
    coil_power_W: float = 2.
    supply_efficiency: float = .9
    dropout_voltage_V: float = 20.
    full_drive_voltage_V: float = 24.

    def __post_init__(self):
        for value in vars(self).values():
            if type(value) not in (int,float) or not math.isfinite(value) or value<=0:raise ValueError('Positive finite actuator parameters required')
        if self.supply_efficiency>1 or self.dropout_voltage_V>=self.full_drive_voltage_V:raise ValueError('Ordered voltage envelope and physical efficiency required')


def validate(state):
    y=np.asarray(state,dtype=float)
    if y.shape!=(3,) or not np.all(np.isfinite(y)) or np.any(y[:2]<0) or np.any(y[:2]>1) or y[2]<0:raise ValueError('Two physical valve fractions and pilot heat required')


def evaluate(p,state,control,bus_V):
    y=np.asarray(state,dtype=float)
    if y.shape!=(3,) or not np.all(np.isfinite(y)) or not math.isfinite(bus_V) or bus_V<=0:raise ValueError('Finite actuator state and positive actual bus required')
    drive=float(np.clip((bus_V-p.dropout_voltage_V)/(p.full_drive_voltage_V-p.dropout_voltage_V),0.,1.)) if control.release and control.powered else 0.
    target=np.array((drive,1.-drive))
    # Supply opening / exhaust closing use energization response. The opposite
    # directions use mechanical return, including loss of release-control power.
    release=np.array((target[0]>y[0],target[1]<y[1]))
    tau=np.where(release,p.release_time_constant_s,p.return_time_constant_s)
    power=p.coil_power_W*drive/p.supply_efficiency
    fractions=tuple(map(float,np.clip(y[:2],0.,1.)))
    return np.array((*( (target-y[:2])/tau ),power)),dict(flow_fractions=fractions,pilot_power_W=power,bus_current_A=power/bus_V,drive_fraction=drive)
