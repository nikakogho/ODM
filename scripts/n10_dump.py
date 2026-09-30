"""Reduced independently bus-powered hysteretic brake chopper.

Short means a shorted switch: the existing physical resistor remains in circuit.
No ideal short, fuse clearing, switching losses or hardware qualification.
"""
from dataclasses import dataclass,replace
import math


@dataclass(frozen=True)
class Parameters:
    off_voltage_V: float = 58.

    def __post_init__(self):
        if type(self.off_voltage_V) not in (int,float) or not math.isfinite(self.off_voltage_V) or self.off_voltage_V<=0:raise ValueError('Positive finite dump release voltage required')


@dataclass(frozen=True)
class State:
    active: bool = False
    fault: str = 'none'

    def __post_init__(self):
        if type(self.active) is not bool or self.fault not in ('none','open','short'):raise ValueError('Explicit dump switch and fault state required')


def select(p,state,bus,on_voltage):
    if not isinstance(state,State) or not math.isfinite(bus) or bus<=0 or not p.off_voltage_V<on_voltage:raise ValueError('Physical dump state and ordered hysteresis required')
    if state.fault=='open':active=False
    elif state.fault=='short':active=True
    else:active=(bus>p.off_voltage_V if state.active else bus>=on_voltage)
    return replace(state,active=active)
