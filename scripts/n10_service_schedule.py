"""Explicit service-phase timing for longer and regenerative supported tests.

Absolute runtime time is not reset; start_s defines the current cycle's epoch.
This reference controller still observes exact state (not N12 qualification).
"""
from dataclasses import dataclass
import math
from scripts import n10_service_control as loss


@dataclass(frozen=True)
class Schedule:
    start_s: float = 0.
    motion_duration_s: float = 1.
    settle_s: float = .4
    brake_return_s: float = .2
    unload_s: float = .3
    hold_s: float = .7
    release_wait_s: float = .2
    charge_before_release_s: float = .2

    def __post_init__(self):
        for name,value in vars(self).items():
            if type(value) not in (int,float) or not math.isfinite(value) or value<0 or (name!='start_s' and value==0):
                raise ValueError('Finite nonnegative epoch and positive phase durations required')
            if abs(value/.01-round(value/.01))>1e-8:
                raise ValueError('Phase boundaries must lie on the 10 ms output grid')

    @property
    def release(self):return self.start_s+self.charge_before_release_s
    @property
    def motion_start(self):return self.release+self.release_wait_s
    @property
    def motion_end(self):return self.motion_start+self.motion_duration_s
    @property
    def motor_stop(self):return self.motion_end+self.settle_s
    @property
    def unload_start(self):return self.motor_stop+self.brake_return_s
    @property
    def isolation_request(self):return self.unload_start+self.unload_s
    @property
    def end(self):return self.isolation_request+self.hold_s

    def target(self,t,length,travel):
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in (t,length,travel)):
            raise ValueError('Finite target inputs required')
        u=max(0.,min(1.,(t-self.motion_start)/self.motion_duration_s))
        return (length+travel*smooth(u),
            travel*(30*u*u-60*u**3+30*u**4)/self.motion_duration_s,
            travel*(60*u-180*u*u+120*u**3)/self.motion_duration_s**2)

    def force(self,s,*,length,travel,mass,motion_authorized,unload_authorized,loss_fraction=.06):
        feed=-mass*9.81
        if s.time<self.release:return feed*smooth((s.time-self.start_s)/.15)
        if unload_authorized and s.time>=self.unload_start:
            return 0. if s.time>=self.isolation_request else feed*(1-smooth((s.time-self.unload_start)/self.unload_s))
        position,velocity,acceleration=self.target(s.time,length,travel if motion_authorized else 0.)
        requested=feed+mass*acceleration-4000*(s.q[6]-position)-1000*(s.v[6]-velocity)
        return loss.compensate(requested,float(s.v[-1]),loss_fraction=loss_fraction)


def smooth(u):
    u=max(0.,min(1.,u));return 10*u**3-15*u**4+6*u**5
