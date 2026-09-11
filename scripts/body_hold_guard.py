"""Body-motion eligibility for entering hold, not a brake-release command.

Loss of eligibility after hold is reported; it must never silently release an
already applied brake. Observations can be delayed but must identify their time.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Parameters:
    maximum_linear_speed:float=.05
    maximum_angular_speed:float=.05
    maximum_age:float=.002

    def __post_init__(self):
        if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in vars(self).values()):raise ValueError('Positive finite body hold thresholds')


def assess(p,*,time,sampled_at,linear_speeds,angular_speeds):
    for t in (time,sampled_at):
        if type(t) not in (int,float) or not math.isfinite(t) or t<0:raise ValueError('Finite nonnegative observation times')
    if sampled_at>time:raise ValueError('Future body observation')
    if not isinstance(linear_speeds,(list,tuple)) or not isinstance(angular_speeds,(list,tuple)) or not 1<=len(linear_speeds)==len(angular_speeds)<=128:raise ValueError('Complete paired body speed observations')
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (*linear_speeds,*angular_speeds)):raise ValueError('Finite nonnegative body speed magnitudes')
    reasons=[]
    if time-sampled_at>p.maximum_age:reasons.append('stale')
    if max(linear_speeds)>=p.maximum_linear_speed:reasons.append('linear_motion')
    if max(angular_speeds)>=p.maximum_angular_speed:reasons.append('angular_motion')
    return dict(allow_hold=not reasons,reasons=reasons,age=time-sampled_at,scope='Entry qualification only; loss after hold is not permission to release brakes')
