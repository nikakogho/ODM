"""Passive shaft/traverse loss primitive for the N10 common-runtime join.

Opt-in common electrical/hybrid runtime join. Assumed loss coefficients need
sensitivity and later calibration; they are not manufacturer efficiency maps.
Gear output and phased traverse remain separate physical ports even with the
motor disconnected. This law gives no static self-locking or holding credit.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Parameters:
    gear_load_fraction:float=.06
    gear_coulomb_Nm:float=0.
    traverse_coulomb_Nm:float=.02
    traverse_viscous_Nm_s:float=.0001
    speed_scale_rad_s:float=.01

    def __post_init__(self):
        for k,v in vars(self).items():
            if type(v) not in (float,int) or not math.isfinite(v) or v<0:raise ValueError('Finite nonnegative loss parameter required')
        if self.gear_load_fraction>.5 or self.speed_scale_rad_s<=0:raise ValueError('Bounded dissipative fraction and positive smoothing speed')


def evaluate(parameters,mesh_torque_Nm,gear_speed_rad_s,traverse_speed_rad_s):
    if not isinstance(parameters,Parameters):raise ValueError('Explicit loss parameters required')
    values=(mesh_torque_Nm,gear_speed_rad_s,traverse_speed_rad_s)
    if any(type(x) not in (float,int) or not math.isfinite(x) for x in values):raise ValueError('Finite torque and shaft speeds required')
    p=parameters
    gear=-(p.gear_coulomb_Nm+p.gear_load_fraction*abs(mesh_torque_Nm))*math.tanh(gear_speed_rad_s/p.speed_scale_rad_s)
    traverse=-p.traverse_coulomb_Nm*math.tanh(traverse_speed_rad_s/p.speed_scale_rad_s)-p.traverse_viscous_Nm_s*traverse_speed_rad_s
    return dict(gear_torque_Nm=gear,traverse_torque_Nm=traverse,gear_heat_W=-gear*gear_speed_rad_s,traverse_heat_W=-traverse*traverse_speed_rad_s)
