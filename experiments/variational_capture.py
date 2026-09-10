"""Finite-aperture ideal receiver events over the rotating hybrid dynamics.

An engineered receiver engages a zero-preload compliant point attachment.
This is not penetration, an arbitrary-wall hook, or detailed keeper contact.
"""
from dataclasses import dataclass,replace
import numpy as np
from . import variational_hybrid as h,variational_environment as e


@dataclass(frozen=True)
class Receiver:
    center: tuple = (3.,.2,.1)
    normal: tuple = (1.,0.,0.)
    aperture: float = .05
    stiffness: float = 10000.
    damping: float = 100.
    capacity: float = 5000.

    def __post_init__(self):
        for vector in (self.center,self.normal):
            if not isinstance(vector,tuple) or len(vector)!=3 or not np.all(np.isfinite(vector)):raise ValueError('Finite receiver vectors')
        if abs(np.linalg.norm(self.normal)-1)>1e-12:raise ValueError('Unit receiver normal')
        for value in (self.aperture,self.stiffness,self.damping,self.capacity):
            if type(value) not in (int,float) or not np.isfinite(value) or value<=0:raise ValueError('Positive receiver inputs')


@dataclass(frozen=True)
class State:
    hybrid: h.State
    anchor: tuple | None = None
    crossed: bool = False
    failed: bool = False
    fracture_heat: float = 0.
    events: tuple = ()


def hook(model,state):
    i=7+3*(model.mechanical.cells-1)
    return np.asarray(state.hybrid.drive.q[i:i+3]),np.asarray(state.hybrid.drive.v[i:i+3])


def environment(base,receiver,state):
    if state.anchor is None or state.failed:return base
    return e.Environment(base.mechanical,(*base.springs,e.Spring(e.Point('world',state.anchor),e.Point('hook'),0.,receiver.stiffness,receiver.damping)))


def load(model,receiver,state):
    if state.anchor is None or state.failed:return 0.
    x,v=hook(model,state)
    return float(np.linalg.norm(receiver.stiffness*(x-state.anchor)+receiver.damping*v))


def accounted(model,base,receiver,state):
    return h.accounted(model,state.hybrid)+environment(base,receiver,state).potential(state.hybrid.drive.q)+state.fracture_heat


def step(model,base,receiver,state,dt,**commands):
    if not np.isfinite(dt) or dt<=0:raise ValueError('Positive timestep')
    if base.mechanical!=model.mechanical:raise ValueError('Shared environmental model required')
    end=state.hybrid.drive.time+dt
    for _ in range(4):
        remaining=min(dt,end-state.hybrid.drive.time)
        if remaining<=0:return state
        env=environment(base,receiver,state)
        def trial(t):return replace(state,hybrid=h.step(model,state.hybrid,t,environment=env,**commands))
        def event(s):
            if not state.crossed and float((hook(model,s)[0]-receiver.center)@receiver.normal)>=0:return 'plane'
            if state.anchor is not None and not state.failed and load(model,receiver,s)>receiver.capacity:return 'failure'
            return None
        candidate=trial(remaining);kind=event(candidate)
        if kind is None:return candidate
        low=0.;high=remaining;right=candidate
        for _ in range(50):
            if high-low<=min(1e-10,dt*1e-5):break
            mid=(high+low)/2;probe=trial(mid)
            if event(probe):high=mid;right=probe
            else:low=mid
        record=dict(time=right.hybrid.drive.time,bracket_start=state.hybrid.drive.time+low,bracket_end=state.hybrid.drive.time+high)
        if kind=='plane':
            position,_=hook(model,right);delta=position-receiver.center;radial=delta-np.dot(delta,receiver.normal)*np.asarray(receiver.normal)
            captured=np.linalg.norm(radial)<=receiver.aperture
            record.update(kind='capture' if captured else 'miss',radial_error=float(np.linalg.norm(radial)))
            state=replace(right,crossed=True,anchor=tuple(map(float,position)) if captured else None,events=(*state.events,record))
        else:
            position,_=hook(model,right);released=.5*receiver.stiffness*float((position-right.anchor)@(position-right.anchor))
            record.update(kind='receiver_failure',load=load(model,receiver,right),released_energy=released)
            state=replace(right,failed=True,fracture_heat=state.fracture_heat+released,events=(*state.events,record))
    raise RuntimeError('Receiver event budget exhausted')
