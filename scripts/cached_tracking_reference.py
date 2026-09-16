"""Candidate: cache only immutable reference-polynomial coefficients."""
from functools import lru_cache
import numpy as np
from numpy.polynomial import Polynomial
from scripts import body_motion_controller as original


@lru_cache(maxsize=128)
def coefficients(p):
    if not isinstance(p,original.Parameters):raise ValueError('Validated tracking parameters')
    accel=Polynomial([0.,0.,30*p.speed/p.ramp**3,-60*p.speed/p.ramp**4,30*p.speed/p.ramp**5]);tau=p.damping/p.stiffness
    particular=sum(((-tau)**j)*accel.deriv(j) for j in range(5))*p.body_mass/p.stiffness
    return accel,particular,particular.deriv(),particular.deriv(2),particular(0.),tau


def reference(p,time):
    if type(time) not in (int,float) or not np.isfinite(time) or time<0:raise ValueError('Finite nonnegative reference time')
    t=min(time,p.ramp);z=t/p.ramp;v=p.speed*(10*z**3-15*z**4+6*z**5);position=p.speed*p.ramp*(2.5*z**4-3*z**5+z**6)+p.speed*max(0.,time-p.ramp)
    accel,particular,first,second,zero,tau=coefficients(p)
    delta=particular(t)-zero*np.exp(-t/tau);delta_rate=first(t)+zero/tau*np.exp(-t/tau);delta_accel=second(t)-zero/tau**2*np.exp(-t/tau)
    a=float(accel(t))
    if time>p.ramp:
        delta*=np.exp(-(time-p.ramp)/tau);delta_rate=-delta/tau;delta_accel=delta/tau**2;a=0.
    state=np.array([position+delta,v+delta_rate,position,v]);derivative=np.array([v+delta_rate,a+delta_accel,v,a]);force=p.body_mass*a+p.winch_mass*(a+delta_accel)
    return state,derivative,float(force)
