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

    @classmethod
    def from_connection_times(cls,*,response_s,connection_s,clutch_Nm=150.,brake_Nm=150.):
        """Linear sensitivity envelope, NOT a measured waveform or time bound.

        Catalogue connection time already includes the response delay.
        """
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (response_s,connection_s)) or response_s<0 or connection_s<=response_s:
            raise ValueError('Connection time must exceed a finite nonnegative response delay')
        return cls(clutch_Nm,brake_Nm,response_s,connection_s-response_s)


def schedule_steps(profile,duration,step=.005):
    """Bounded application with every actuator corner on a saved boundary."""
    if not isinstance(profile,Profile) or any(type(x) not in (int,float) or not math.isfinite(x) for x in (duration,step)) or not 0<step<=.05 or not 0<duration<=1. or duration+1e-12<profile.delay_s+profile.rise_s:
        raise ValueError('Finite complete brake application up to one second')
    counts=[]
    for value in (duration,profile.delay_s,profile.rise_s):
        count=round(value/step)
        if not math.isclose(count*step,value,rel_tol=0.,abs_tol=1e-12):raise ValueError('Actuator corners must align with saved interval boundaries')
        counts.append(count)
    if counts[0]<1 or counts[2]<1:raise ValueError('At least one rise and application interval')
    return counts[0],counts[1]
