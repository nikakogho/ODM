"""Actual authorization clocks for delayed holding-brake transfer.

Pure controller timing, not physical actuator delay or measured-signal control.
"""
from dataclasses import dataclass,replace
import math
from scripts.n10_service_schedule import Schedule,smooth


@dataclass(frozen=True)
class Transfer:
    profile: Schedule
    unload_at_s: float | None = None
    isolated_at_s: float | None = None
    allowance_s: float = 1.

    def __post_init__(self):
        if not isinstance(self.profile,Schedule) or not math.isfinite(self.allowance_s) or self.allowance_s<=0:raise ValueError('Explicit schedule and finite transfer allowance required')
        if self.unload_at_s is not None:
            if not math.isfinite(self.unload_at_s) or not self.profile.unload_start-1e-12<=self.unload_at_s<=self.last_unload+1e-12:raise ValueError('Unload epoch outside guarded transfer window')
        if self.isolated_at_s is not None:
            if self.unload_at_s is None or not math.isfinite(self.isolated_at_s) or not self.isolation_request-1e-12<=self.isolated_at_s<=self.deadline-self.profile.hold_s+1e-12:raise ValueError('Isolation must follow full actual unloading ramp and leave full hold')

    @property
    def deadline(self):return self.profile.end+self.allowance_s
    @property
    def last_unload(self):return self.deadline-self.profile.unload_s-self.profile.hold_s
    @property
    def isolation_request(self):return math.inf if self.unload_at_s is None else self.unload_at_s+self.profile.unload_s
    @property
    def completion(self):return self.deadline if self.isolated_at_s is None else max(self.profile.end,self.isolated_at_s+self.profile.hold_s)

    def authorize(self,now,holding_ready):
        if type(holding_ready) is not bool or not math.isfinite(now):raise ValueError('Finite clock and explicit actual holding verdict required')
        if self.unload_at_s is not None:return self
        if holding_ready and self.profile.unload_start-1e-12<=now<=self.last_unload+1e-12:return replace(self,unload_at_s=now)
        return self

    def isolate(self,now,ready):
        if type(ready) is not bool or not math.isfinite(now):raise ValueError('Finite clock and explicit isolation verdict required')
        if self.isolated_at_s is not None:return self
        if ready and self.isolation_request-1e-12<=now<=self.deadline-self.profile.hold_s+1e-12:return replace(self,isolated_at_s=now)
        return self

    def command(self,state,*,length,travel,mass,motion_authorized,loss_fraction=.06):
        if self.unload_at_s is not None and state.time>=self.unload_at_s:
            return -mass*9.81*(1-smooth((state.time-self.unload_at_s)/self.profile.unload_s))
        return self.profile.force(state,length=length,travel=travel,mass=mass,motion_authorized=motion_authorized,
            unload_authorized=False,loss_fraction=loss_fraction)
