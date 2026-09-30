"""Reduced independently bus-powered hysteretic brake chopper.

Short means a shorted switch: the existing physical resistor remains in circuit.
No ideal short, fuse clearing, switching losses or hardware qualification.
"""
from dataclasses import dataclass,replace
import math


@dataclass(frozen=True)
class Parameters:
    off_voltage_V: float = 58.
    thermal_hysteresis_K: float | None = None

    def __post_init__(self):
        if type(self.off_voltage_V) not in (int,float) or not math.isfinite(self.off_voltage_V) or self.off_voltage_V<=0:raise ValueError('Positive finite dump release voltage required')
        v=self.thermal_hysteresis_K
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<=0):raise ValueError('Positive finite thermal recovery hysteresis required')


@dataclass(frozen=True)
class State:
    active: bool = False
    fault: str = 'none'
    thermal_tripped: bool = False

    def __post_init__(self):
        if type(self.active) is not bool or type(self.thermal_tripped) is not bool or self.fault not in ('none','open','short'):raise ValueError('Explicit dump switch and fault state required')


def select(p,state,bus,on_voltage,temperature=None,shutdown=None):
    if not isinstance(state,State) or not math.isfinite(bus) or bus<=0 or not p.off_voltage_V<on_voltage:raise ValueError('Physical dump state and ordered hysteresis required')
    tripped=state.thermal_tripped
    if p.thermal_hysteresis_K is None:
        if tripped:raise ValueError('Thermal trip memory requires protection model')
    else:
        if temperature is None or shutdown is None or not math.isfinite(temperature) or not math.isfinite(shutdown) or temperature<=0 or shutdown<=p.thermal_hysteresis_K:raise ValueError('Owned positive temperature and recovery threshold required')
        tripped=bool(temperature>shutdown-p.thermal_hysteresis_K if tripped else temperature>=shutdown)
    if state.fault=='open':active=False
    elif state.fault=='short':active=True
    elif tripped:active=False
    else:active=(bus>p.off_voltage_V if state.active else bus>=on_voltage)
    return replace(state,active=active,thermal_tripped=tripped)
