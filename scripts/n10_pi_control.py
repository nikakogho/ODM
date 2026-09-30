"""Bounded sampled integral correction, with explicit serializable memory."""
from dataclasses import dataclass,replace
import math


@dataclass(frozen=True)
class Parameters:
    kp_N_m: float=4000.
    kd_N_s_m: float=1000.
    ki_N_m_s: float=4000.
    integral_limit_N: float=200.
    sample_s: float=.01

    def __post_init__(self):
        if any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in vars(self).values()):raise ValueError('Positive finite control parameters required')


@dataclass(frozen=True)
class Memory:
    time_s: float
    error_m: float=0.
    integral_N: float=0.

    def __post_init__(self):
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in vars(self).values()) or self.time_s<0:raise ValueError('Finite controller memory required')

    def update(self,p,time_s,error_m,*,active):
        if type(active) is not bool or not math.isfinite(time_s) or not math.isfinite(error_m) or time_s<self.time_s-1e-12:raise ValueError('Causal finite controller sample required')
        dt=max(0.,time_s-self.time_s)
        if dt>p.sample_s+1e-9:raise ValueError('Controller sample clock skipped')
        change=0. if not active else -.5*p.ki_N_m_s*(self.error_m+error_m)*dt
        value=max(-p.integral_limit_N,min(p.integral_limit_N,self.integral_N+change))
        return Memory(time_s,error_m,value)


def force(p,memory,*,mass,position_error,velocity_error,acceleration):
    if not math.isfinite(mass) or mass<=0 or not all(math.isfinite(x) for x in (position_error,velocity_error,acceleration)):raise ValueError('Finite physical control inputs required')
    return -mass*9.81+mass*acceleration-p.kp_N_m*position_error-p.kd_N_s_m*velocity_error+memory.integral_N


def command(p,memory,profile,state,*,length,travel,mass,motion_authorized,unload_at=None,unload_force=None):
    """Exact-state PD plus sampled integral; no loss-law inversion.

    The actual force request at authorized unloading is ramped continuously.
    This is not a sampled/noisy sensor model or saturation-aware antiwindup.
    """
    from scripts.n10_service_schedule import smooth
    if unload_at is not None and state.time>=unload_at:
        if unload_force is None or not math.isfinite(unload_force):raise ValueError('Owned unloading force required')
        return unload_force*(1-smooth((state.time-unload_at)/profile.unload_s))
    if state.time<profile.release:return -mass*9.81*smooth((state.time-profile.start_s)/.15)
    q,v,a=profile.target(float(state.time),length,travel if motion_authorized else 0.)
    return force(p,memory,mass=mass,position_error=state.q[6]-q,velocity_error=state.v[6]-v,acceleration=a)
