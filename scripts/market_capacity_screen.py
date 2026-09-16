"""Necessary quasistatic capacity bounds; never hardware approval.

Current is an ideal SI KV conversion, not a verified phase-current convention.
Efficiency is a scenario bound, not a measured catalogue efficiency map.
"""
from dataclasses import dataclass,asdict
import math


@dataclass(frozen=True)
class Inputs:
    person_kg:float=120.
    other_kit_kg:float=16.
    drives:int=2
    gearbox_kg:float=4.5
    limiter_kg:float=2.48
    motor_kg:float=1.4
    carried_budget_kg:float=40.
    supported_lines:int=1
    angle_from_vertical_deg:float=0.
    upward_acceleration_m_s2:float=1.
    drum_radius_m:float=.055
    ratio:float=25.
    efficiency:float=.85
    motor_kv_rpm_per_volt:float=140.
    current_limit_A:float=100.
    gearbox_duty_torque_Nm:float=142.
    limiter_max_setting_Nm:float=149.
    limiter_fractional_tolerance:float=.1

    def __post_init__(self):
        for key,value in asdict(self).items():
            if type(value) not in (int,float) or not math.isfinite(value):
                raise ValueError('Finite scalar inputs: '+key)
        if type(self.drives) is not int or type(self.supported_lines) is not int or not 1<=self.supported_lines<=self.drives<=2:
            raise ValueError('One or two drives and actual load-bearing lines')
        nonnegative=('other_kit_kg','gearbox_kg','limiter_kg','motor_kg','upward_acceleration_m_s2')
        positive=('person_kg','carried_budget_kg','drum_radius_m','ratio','motor_kv_rpm_per_volt','current_limit_A','gearbox_duty_torque_Nm','limiter_max_setting_Nm')
        if any(getattr(self,k)<0 for k in nonnegative) or any(getattr(self,k)<=0 for k in positive):
            raise ValueError('Positive capacities and nonnegative masses/acceleration')
        if not 0<self.efficiency<=1 or not 0<=self.limiter_fractional_tolerance<1 or not 0<=self.angle_from_vertical_deg<90:
            raise ValueError('Physical efficiency, fractional tolerance and cable angle')


def assess(p):
    if not isinstance(p,Inputs):raise ValueError('Explicit capacity inputs')
    carried=p.other_kit_kg+p.drives*(p.gearbox_kg+p.limiter_kg+p.motor_kg)
    mass=p.person_kg+carried
    force=mass*(9.81+p.upward_acceleration_m_s2)/(p.supported_lines*math.cos(math.radians(p.angle_from_vertical_deg)))
    torque=force*p.drum_radius_m
    kt=60/(2*math.pi*p.motor_kv_rpm_per_volt)
    current=torque/(p.ratio*p.efficiency*kt)
    # Low realization must carry demand; high realization must not exceed
    # the selected gearbox duty torque. Catalogue setting range is nominal.
    low=torque/(1-p.limiter_fractional_tolerance)
    high=min(p.limiter_max_setting_Nm,p.gearbox_duty_torque_Nm/(1+p.limiter_fractional_tolerance))
    checks=dict(carried_mass=carried<=p.carried_budget_kg,motor_current=current<=p.current_limit_A,
                gearbox_duty=torque<=p.gearbox_duty_torque_Nm,limiter_setting_exists=low<=high)
    return dict(inputs=asdict(p),carried_mass_kg=carried,total_mass_kg=mass,line_force_N=force,drum_torque_Nm=torque,
                ideal_motor_current_A=current,limiter_nominal_interval_Nm=[low,high] if low<=high else None,
                checks=checks,necessary_conditions_pass=all(checks.values()),hardware_ready=False,
                unresolved=['motor current convention and thermal map','gearbox speed and thermal duty','limiter wear and slip energy',
                            'brake dynamic energy and independent load path','mounts bearings drum and rope geometry','shock and cable dynamics'])
