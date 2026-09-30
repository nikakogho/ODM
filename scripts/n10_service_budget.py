"""Duration-scaled review budget for the explicitly longer fresh bank mission.

This changes no physical, error, controller-clock or per-interval limit.
Default/legacy missions retain 1800 seconds. It is not a continuation policy.
"""
import math
from scripts.n10_absolute_schedule import Schedule
from scripts.n10_transfer_timing import Transfer


def ceiling(*,fresh_bank,initial_charge_s,release_wait_s):
    if type(fresh_bank) is not bool:raise ValueError('Explicit fresh-bank scope required')
    nominal=Schedule(motion_duration_s=1.5,settle_s=.9,charge_before_release_s=.2,release_wait_s=1.)
    candidate=Schedule(motion_duration_s=1.5,settle_s=.9,charge_before_release_s=initial_charge_s,
        release_wait_s=1. if release_wait_s is None else release_wait_s)
    if not fresh_bank:return 1800.
    scaled=1800*max(1.,Transfer(candidate).deadline/Transfer(nominal).deadline)
    # Round accounting ceilings upward, never numerical or physical thresholds.
    return min(6000.,100.*math.ceil(scaled/100.-1e-12))


def validate(budget_s,**kwargs):
    limit=ceiling(**kwargs)
    if type(budget_s) not in (int,float) or not math.isfinite(budget_s) or not 0<budget_s<=limit:
        raise ValueError('Positive duration-scaled service review budget required')
    return limit
