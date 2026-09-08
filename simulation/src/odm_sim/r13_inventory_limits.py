"""Explicit reserve-stop configuration and localization signals."""
from dataclasses import dataclass
import math
from .stage12a2_energy_ports import finite,EnergyError


@dataclass(frozen=True)
class Limits:
    minimum: float
    maximum: float
    restitution: float = 0.
    def __post_init__(self):
        finite(self.minimum,'minimum retained inventory',positive=True)
        finite(self.maximum,'maximum operating inventory',positive=True)
        finite(self.restitution,'inventory restitution',nonnegative=True)
        if self.minimum>=self.maximum or self.restitution>1: raise EnergyError('invalid inventory stop limits')
    def value(self,side):
        if side not in ('empty','full'): raise EnergyError('invalid inventory stop side')
        return self.minimum if side=='empty' else self.maximum


class Crossing(EnergyError):
    def __init__(self,side):
        self.side=side; super().__init__('inventory '+side+' stop requires localization')


class Release(EnergyError):
    def __init__(self,side):
        self.side=side; super().__init__('inventory '+side+' stop requires release localization')


def crossing(limits,length,speed):
    tolerance=64*math.ulp(max(1.,abs(speed)))
    if length<limits.minimum or (length==limits.minimum and speed < -tolerance): return 'empty'
    if length>limits.maximum or (length==limits.maximum and speed > tolerance): return 'full'
    return None
