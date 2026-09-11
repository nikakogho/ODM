"""Restartable capture-arrest/retrieval supervisor for the supported fixture."""
from dataclasses import dataclass,replace
from simulation.src.odm_sim.stage12a2_energy_ports import finite


@dataclass(frozen=True)
class Parameters:
    engagement_delay: float = .05
    clutch_capacity: float = 10.
    clutch_ramp_rate: float = 100.
    target_tension: float = 100.
    speed_gain: float = 200.
    force_limit: float = 250.
    arrest_enabled: bool = True
    arrest_delay: float = .005
    arrest_ramp: float = .005
    arrest_capacity: float = 10.
    earliest_release: float = .2
    synchronization_speed: float = .01
    hold_capacity: float = 10.
    hold_ramp: float = .03
    hold_duration: float = .1
    hold_speed: float = .01
    hold_tension_tolerance: float = 2.
    approach_enabled: bool = False
    approach_terminal_speed: float = .5
    approach_deceleration: float = 30.
    approach_force_gain: float = 200.
    approach_brake_capacity: float = 10.

    def __post_init__(self):
        if type(self.arrest_enabled) is not bool or type(self.approach_enabled) is not bool:raise ValueError('Explicit control booleans required')
        for key,value in vars(self).items():
            if key not in ('arrest_enabled','approach_enabled'):finite(value,key,positive=key not in ('engagement_delay','arrest_delay'),nonnegative=True)
        if self.earliest_release<self.arrest_delay+self.arrest_ramp:raise ValueError('Release precedes arrest ramp')


@dataclass(frozen=True)
class State:
    quiet_since: float | None = None
    hold_time: float | None = None
    arrest_release_time: float | None = None


def validate(s,time):
    if not isinstance(s,State):raise ValueError('Controller state required')
    finite(time,'time',nonnegative=True)
    for value in vars(s).values():
        if value is not None:
            finite(value,'controller event time',nonnegative=True)
            if value>time:raise ValueError('Controller event is in the future')


def update(p,s,*,time,capture_time,tension,payout_speed,hook_speed,gear_line_speed,remaining_distance=None,radius=None,allow_hold=True):
    validate(s,time)
    if type(allow_hold) is not bool:raise ValueError('Explicit hold qualification boolean')
    for x in (tension,payout_speed,hook_speed,gear_line_speed):finite(x,'observation')
    if capture_time is not None:
        finite(capture_time,'capture time',nonnegative=True)
        if capture_time>time:raise ValueError('Capture in future')
    elif any(x is not None for x in vars(s).values()):raise ValueError('Controller events require capture')
    elapsed=0. if capture_time is None else time-capture_time
    active=capture_time is not None and elapsed>p.engagement_delay
    capacity=min(p.clutch_capacity,p.clutch_ramp_rate*max(0.,elapsed-p.engagement_delay)) if active else 0.
    request=max(-p.force_limit,min(p.force_limit,-p.target_tension-p.speed_gain*payout_speed)) if active else 0.
    arresting=p.arrest_enabled and capture_time is not None and s.arrest_release_time is None
    if arresting:
        if elapsed>=p.earliest_release and capacity>=p.clutch_capacity and abs(payout_speed)<p.synchronization_speed and abs(gear_line_speed-payout_speed)<p.synchronization_speed:
            s=replace(s,arrest_release_time=time);arresting=False
        else:request=0.
    quiet=(allow_hold and active and not arresting and abs(tension-p.target_tension)<p.hold_tension_tolerance
           and abs(payout_speed)<p.hold_speed and abs(hook_speed)<p.hold_speed)
    if quiet:
        if s.quiet_since is None:s=replace(s,quiet_since=time)
        if time-s.quiet_since>=p.hold_duration and s.hold_time is None:s=replace(s,hold_time=time)
    else:s=replace(s,quiet_since=None)
    brake=0. if s.hold_time is None else min(p.hold_capacity,p.hold_capacity*(time-s.hold_time)/p.hold_ramp)
    if arresting:brake=max(brake,min(p.arrest_capacity,p.arrest_capacity*max(0.,elapsed-p.arrest_delay)/p.arrest_ramp))
    if p.approach_enabled and capture_time is None:
        finite(remaining_distance,'measured remaining travel')
        finite(radius,'drum radius',positive=True)
        target=(p.approach_terminal_speed**2+2*p.approach_deceleration*max(0.,remaining_distance))**.5
        brake=min(p.approach_brake_capacity,radius*p.approach_force_gain*max(0.,payout_speed-target))
    return s,dict(capacity=capacity,request=request,brake=brake)
