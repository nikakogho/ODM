"""Necessary quasi-static sizing bounds, never a hardware approval."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Inputs:
    person_mass:float=120.
    carried_mass:float=40.
    radius:float=.07
    acceleration:float=1.
    speed:float=1.
    efficiency:float=.85
    bus_voltage:float=42.
    resistance:float=.16
    kv:float=140.
    current_limit:float=100.
    maximum_motor_rpm:float=8000.

    def __post_init__(self):
        for key,value in vars(self).items():
            if type(value) not in (int,float) or not math.isfinite(value) or value<0:raise ValueError('Finite nonnegative sizing inputs')
            if key not in ('carried_mass','acceleration','speed') and value==0:raise ValueError('Positive sizing scale')
        if self.efficiency>1:raise ValueError('Efficiency cannot exceed unity')


def evaluate(p,ratio):
    if type(ratio) not in (int,float) or not math.isfinite(ratio) or ratio<1:raise ValueError('Finite reduction ratio at least one')
    kt=60/(2*math.pi*p.kv);force=(p.person_mass+p.carried_mass)*(9.81+p.acceleration);torque=force*p.radius
    current=torque/(p.efficiency*ratio*kt);omega=ratio*p.speed/p.radius;voltage=p.resistance*current+kt*omega
    output=force*p.speed;shaft=torque/(p.efficiency*ratio)*omega
    return dict(ratio=ratio,force_N=force,output_torque_Nm=torque,motor_current_A=current,motor_rpm=omega*60/(2*math.pi),required_voltage_V=voltage,motor_resistive_loss_W=p.resistance*current**2,gear_loss_W=shaft-output,output_power_W=output,electrical_power_W=voltage*current,passes_necessary_bounds=current<=p.current_limit and voltage<=p.bus_voltage and omega*60/(2*math.pi)<=p.maximum_motor_rpm)


def ratio_interval(p):
    kt=60/(2*math.pi*p.kv);torque=(p.person_mass+p.carried_mass)*(9.81+p.acceleration)*p.radius
    lower=max(1.,torque/(p.efficiency*kt*p.current_limit));a=p.resistance*torque/(p.efficiency*kt)
    if p.speed==0:return (max(lower,a/p.bus_voltage),None)
    b=kt*p.speed/p.radius;disc=p.bus_voltage**2-4*a*b
    if disc<0:return None
    # Stable smaller root; avoid subtracting almost equal numbers.
    low=2*a/(p.bus_voltage+math.sqrt(disc));high=(p.bus_voltage+math.sqrt(disc))/(2*b)
    lower=max(lower,low);upper=min(high,p.maximum_motor_rpm*2*math.pi/60*p.radius/p.speed)
    return (lower,upper) if lower<=upper else None
