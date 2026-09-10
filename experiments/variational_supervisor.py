"""Fixed digital controller clock, independent of physics timestep refinement."""
from dataclasses import dataclass,replace,field
import math
from work.material_runtime import controller


@dataclass(frozen=True)
class Parameters:
    feedback: controller.Parameters = field(default_factory=controller.Parameters)
    period: float = .001

    def __post_init__(self):
        if type(self.period) not in (int,float) or not math.isfinite(self.period) or self.period<=0:raise ValueError('Positive controller period')
        if not isinstance(self.feedback,controller.Parameters):raise ValueError('Explicit feedback parameters')


@dataclass(frozen=True)
class State:
    feedback: controller.State = field(default_factory=controller.State)
    next_tick: int = 0
    held: tuple | None = None


def validate(p,s,time):
    controller.validate(s.feedback,time)
    if type(s.next_tick) is not int or s.next_tick<0:raise ValueError('Nonnegative integer controller tick')
    if s.held is None:
        if s.next_tick!=0:raise ValueError('Missing held command')
    elif not isinstance(s.held,tuple) or len(s.held)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in s.held) or min(s.held[0],s.held[2])<0:raise ValueError('Complete finite held command')


def update(p,s,*,time,**observations):
    validate(p,s,time);tick_time=p.period*s.next_tick;tol=64*math.ulp(max(1.,abs(time),abs(tick_time)))
    if time<tick_time-tol:return s
    if time>tick_time+tol:raise ValueError('Controller tick skipped by integration')
    feedback,command=controller.update(p.feedback,s.feedback,time=time,**observations)
    return State(feedback,s.next_tick+1,(command['capacity'],command['request'],command['brake']))


def step_limit(p,s,time):
    validate(p,s,time);remaining=p.period*s.next_tick-time
    if remaining<=0:raise ValueError('Sample the due controller before integration')
    return remaining
