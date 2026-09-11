"""Linear compliant-load tracking reference; no hardware controller claim."""
from dataclasses import dataclass
import numpy as np
from numpy.polynomial import Polynomial
from scipy.linalg import solve_continuous_are


@dataclass(frozen=True)
class Parameters:
    body_mass:float
    winch_mass:float
    stiffness:float
    damping:float
    ramp:float=.2
    speed:float=.1
    position_scale:float=.01
    speed_scale:float=.1
    force_scale:float=100.

    def __post_init__(self):
        if any(type(v) not in (int,float) or not np.isfinite(v) or v<=0 for v in vars(self).values()):raise ValueError('Positive finite tracking parameters')


def plant(p):
    m=p.body_mass;j=p.winch_mass;k=p.stiffness;c=p.damping
    a=np.array([[0,1,0,0],[-k/j,-c/j,k/j,c/j],[0,0,0,1],[k/m,c/m,-k/m,-c/m]])
    b=np.array([[0],[1/j],[0],[0]])
    return a,b


def gain(p):
    a,b=plant(p);q=np.diag([1/p.position_scale**2,1/p.speed_scale**2]*2);r=np.array([[1/p.force_scale**2]])
    riccati=solve_continuous_are(a,b,q,r)
    return np.linalg.solve(r,b.T@riccati).ravel()


def reference(p,time):
    if type(time) not in (int,float) or not np.isfinite(time) or time<0:raise ValueError('Finite nonnegative reference time')
    t=min(time,p.ramp);z=t/p.ramp;v=p.speed*(10*z**3-15*z**4+6*z**5);position=p.speed*p.ramp*(2.5*z**4-3*z**5+z**6)+p.speed*max(0.,time-p.ramp)
    accel=Polynomial([0.,0.,30*p.speed/p.ramp**3,-60*p.speed/p.ramp**4,30*p.speed/p.ramp**5]);tau=p.damping/p.stiffness
    particular=sum(((-tau)**j)*accel.deriv(j) for j in range(5))*p.body_mass/p.stiffness
    delta=particular(t)-particular(0.)*np.exp(-t/tau);delta_rate=particular.deriv()(t)+particular(0.)/tau*np.exp(-t/tau);delta_accel=particular.deriv(2)(t)-particular(0.)/tau**2*np.exp(-t/tau)
    a=float(accel(t))
    if time>p.ramp:
        delta*=np.exp(-(time-p.ramp)/tau);delta_rate=-delta/tau;delta_accel=delta/tau**2;a=0.
    state=np.array([position+delta,v+delta_rate,position,v]);derivative=np.array([v+delta_rate,a+delta_accel,v,a]);force=p.body_mass*a+p.winch_mass*(a+delta_accel)
    return state,derivative,float(force)


def stopping_reference(p,time,stop_at):
    """Superpose a delayed negative ramp; stop_at is deceleration start."""
    if type(stop_at) not in (int,float) or not np.isfinite(stop_at) or stop_at<p.ramp:
        raise ValueError('Deceleration must start at or after the acceleration ramp')
    state,rate,force=reference(p,time)
    if time>=stop_at:
        delayed,delayed_rate,delayed_force=reference(p,time-stop_at)
        state=state-delayed;rate=rate-delayed_rate;force-=delayed_force
    return state,rate,float(force)


def command(p,k,time,state,stop_at=None):
    state=np.asarray(state,dtype=float);k=np.asarray(k,dtype=float)
    if state.shape!=(4,) or k.shape!=(4,) or not np.all(np.isfinite(np.r_[state,k])):raise ValueError('Four finite mechanical states and gains')
    target,_,feed=reference(p,time) if stop_at is None else stopping_reference(p,time,stop_at)
    return float(feed-k@(state-target)),target
