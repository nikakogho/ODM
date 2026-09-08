"""Finite smooth-layer wound storage with explicit advected kinetic energy.

This is an annular packing approximation, not discrete crossover geometry.
The selected end constraint is an ideal inelastic hard stop, with impulse and
impact loss reported explicitly; it cannot predict peak impact force.
"""
from dataclasses import dataclass, replace
import math
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Reel:
    core: float = .03
    flange: float = .08
    width: float = .08
    diameter: float = .003
    packing: float = .8
    density: float = .015
    core_inertia: float = .001

    def __post_init__(self):
        for name in ('core','flange','width','diameter','packing','density','core_inertia'):
            finite(getattr(self,name),name,positive=True)
        if self.flange<=self.core or self.packing>1: raise EnergyError('invalid reel geometry')

    @property
    def alpha(self): return self.diameter**2/(4*self.width*self.packing)

    @property
    def capacity(self): return (self.flange**2-self.core**2)/self.alpha

    def geometry(self,length):
        finite(length,'stored length',nonnegative=True)
        if length>self.capacity: raise EnergyError('overfilled reel')
        return (math.sqrt(self.core**2+self.alpha*length),
                self.core_inertia+self.density*(self.core**2*length+.5*self.alpha*length**2))


@dataclass(frozen=True)
class State:
    length: float
    omega: float = 0.
    time: float = 0.
    angle: float = 0.
    work: float = 0.
    advected_energy: float = 0.
    advected_angular_momentum: float = 0.
    impact_loss: float = 0.
    stop_impulse: float = 0.
    stops: int = 0


def energy(reel,state): return .5*reel.geometry(state.length)[1]*state.omega**2


def _trial(reel,state,torque,h):
    # Extrapolation is solely for bracketing an event; never return an
    # out-of-inventory state as an accepted physical trajectory.
    def rhs(y):
        length,w,*_=y
        radius,inertia=reel.geometry(min(reel.capacity,max(0.,length)))
        return (-radius*w,torque/inertia,w,torque*w,.5*reel.density*radius**3*w**3,reel.density*radius**3*w*w)
    y=(state.length,state.omega,state.angle,state.work,state.advected_energy,state.advected_angular_momentum)
    def shift(k,f): return tuple(a+h*f*b for a,b in zip(y,k))
    k1=rhs(y); k2=rhs(shift(k1,.5)); k3=rhs(shift(k2,.5)); k4=rhs(shift(k3,1))
    z=tuple(a+h*(b+2*c+2*d+e)/6 for a,b,c,d,e in zip(y,k1,k2,k3,k4))
    return replace(state,length=z[0],omega=z[1],angle=z[2],work=z[3],advected_energy=z[4],advected_angular_momentum=z[5],time=state.time+h)


def step(reel,state,torque,dt):
    finite(dt,'dt',positive=True); finite(torque,'torque'); reel.geometry(state.length)
    for name in ('omega','angle','work','advected_energy','advected_angular_momentum','stop_impulse'): finite(getattr(state,name),name)
    for name in ('time','impact_loss'): finite(getattr(state,name),name,nonnegative=True)
    if type(state.stops) is not int or state.stops<0: raise EnergyError('invalid stop count')
    impacting=(state.length==0 and state.omega>0) or (state.length==reel.capacity and state.omega<0)
    if impacting:
        inertia=reel.geometry(state.length)[1]
        stopped=replace(state,omega=0.,impact_loss=state.impact_loss+energy(reel,state),
                        stop_impulse=state.stop_impulse-inertia*state.omega,stops=state.stops+1)
        return step(reel,stopped,torque,dt)
    holding=state.omega==0 and ((state.length==0 and torque>=0) or (state.length==reel.capacity and torque<=0))
    if holding:
        inertia=reel.geometry(state.length)[1]
        return replace(state,omega=0.,time=state.time+dt,impact_loss=state.impact_loss+energy(reel,state),
                       stop_impulse=state.stop_impulse-inertia*state.omega-torque*dt,
                       stops=state.stops+int(state.omega!=0))
    trial=_trial(reel,state,torque,dt)
    if state.omega*trial.omega<0:
        # Monotone angular velocity under constant torque. Resolve its reversal
        # before checking inventory, so an excursion cannot hide in a valid
        # end-of-step inventory after returning from a crossed limit.
        lo,hi=0.,dt
        for _ in range(50):
            mid=(lo+hi)/2
            if state.omega*_trial(reel,state,torque,mid).omega<0: hi=mid
            else: lo=mid
        first=_segment(reel,state,torque,hi)
        return step(reel,first,torque,dt-hi) if dt>hi else first
    return _segment(reel,state,torque,dt)


def _segment(reel,state,torque,dt):
    trial=_trial(reel,state,torque,dt)
    if 0<=trial.length<=reel.capacity: return trial
    boundary=0. if trial.length<0 else reel.capacity
    lo,hi=0.,dt
    for _ in range(50):
        mid=(lo+hi)/2; value=_trial(reel,state,torque,mid).length
        if (value<boundary if boundary==0 else value>boundary): hi=mid
        else: lo=mid
    event=replace(_trial(reel,state,torque,hi),length=boundary)
    inertia=reel.geometry(boundary)[1]
    stopped=replace(event,omega=0.,impact_loss=event.impact_loss+energy(reel,event),
                    stop_impulse=event.stop_impulse-inertia*event.omega,stops=event.stops+1)
    return step(reel,stopped,torque,dt-hi) if dt>hi else stopped
