"""Assumed delayed linear torque-capacity ramp, consistent with Stage 4.

This is a parameterized actuator envelope, not an electromagnetic brake model.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Profile:
    clutch_Nm:float=150.
    brake_Nm:float=150.
    delay_s:float=0.
    rise_s:float=.05

    def __post_init__(self):
        if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in (self.clutch_Nm,self.brake_Nm,self.delay_s)) or type(self.rise_s) not in (int,float) or not math.isfinite(self.rise_s) or self.rise_s<=0:
            raise ValueError('Finite nonnegative capacities/delay and positive application time')

    def at(self,time):
        if type(time) not in (int,float) or not math.isfinite(time) or time<0:raise ValueError('Finite nonnegative actuator clock')
        return self.clutch_Nm,self.brake_Nm*min(1.,max(0.,(time-self.delay_s)/self.rise_s))
