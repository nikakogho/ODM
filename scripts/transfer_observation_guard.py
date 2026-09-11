"""Fail-closed sampled disconnect eligibility; never commands brake release."""
from dataclasses import dataclass
import math


def number(value):
    return type(value) in (int,float) and math.isfinite(value)


@dataclass(frozen=True)
class Parameters:
    current_limit:float=1.
    speed_limit:float=1.
    torque_limit:float=1.
    dwell:float=.01
    maximum_age:float=.002
    maximum_gap:float=.002

    def __post_init__(self):
        if any(not number(v) or v<=0 for v in vars(self).values()):raise ValueError('Positive finite observation guard parameters')


@dataclass(frozen=True)
class Observation:
    sampled_at:float
    current:float
    speed:float
    torque:float
    current_error:float
    speed_error:float
    torque_error:float

    def __post_init__(self):
        if any(not number(v) for v in vars(self).values()) or min(self.sampled_at,self.current_error,self.speed_error,self.torque_error)<0:raise ValueError('Finite sample with explicit nonnegative absolute error bounds')


@dataclass(frozen=True)
class State:
    time:float=0.
    last_sample:float|None=None
    quiet_since:float|None=None

    def __post_init__(self):
        if not number(self.time) or self.time<0:raise ValueError('Finite nonnegative guard clock')
        for t in (self.last_sample,self.quiet_since):
            if t is not None and (not number(t) or not 0<=t<=self.time):raise ValueError('Guard history within current clock')
        if self.quiet_since is not None and (self.last_sample is None or self.quiet_since>self.last_sample):raise ValueError('Ordered quiet sample history')


def update(p,state,*,time,observation,brake_confirmed):
    if not isinstance(p,Parameters) or not isinstance(state,State) or not number(time) or time<state.time or type(brake_confirmed) is not bool:raise ValueError('Typed guard and monotone clock with explicit brake confirmation')
    reasons=[];quiet=state.quiet_since;last=state.last_sample
    if observation is None:return State(time,last,None),dict(allow_disconnect=False,reasons=['missing_observation'])
    if not isinstance(observation,Observation) or observation.sampled_at>time:raise ValueError('Present nonfuture observation')
    stamp=observation.sampled_at
    if last is not None and stamp<=last:
        # A repeated or reordered sample cannot manufacture dwell time.
        return State(time,last,None),dict(allow_disconnect=False,reasons=['nonadvancing_observation'])
    if time-stamp>p.maximum_age:reasons.append('stale')
    if not brake_confirmed:reasons.append('brake_not_confirmed')
    for name,limit in (('current',p.current_limit),('speed',p.speed_limit),('torque',p.torque_limit)):
        if abs(getattr(observation,name))+getattr(observation,name+'_error')>=limit:reasons.append(name+'_not_bounded_quiet')
    if last is not None and stamp-last>p.maximum_gap:quiet=None
    if reasons:quiet=None
    elif quiet is None:quiet=stamp
    eligible=quiet is not None and stamp-quiet>=p.dwell
    return State(time,stamp,quiet),dict(allow_disconnect=eligible,reasons=reasons if reasons else ([] if eligible else ['insufficient_dwell']))
