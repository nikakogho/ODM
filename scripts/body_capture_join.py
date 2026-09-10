"""Ideal finite-aperture receiver events with articulated body feedback.

No state reconstruction at capture. Receiver compliance enters the same
environmental force path as the launcher and straps. Not detailed latch contact.
"""
from dataclasses import dataclass,replace
import numpy as np
from scripts import body_hybrid_join as h
from experiments import variational_capture as receiver,variational_environment as e

Receiver=receiver.Receiver


@dataclass(frozen=True)
class State:
    hybrid: h.State
    anchor: tuple | None = None
    crossed: bool = False
    failed: bool = False
    fracture_heat: float = 0.
    events: tuple = ()


def hook(model,state):
    i=7+3*(model.mechanical.mechanical.cells-1)
    return np.asarray(state.hybrid.drive.q[i:i+3]),np.asarray(state.hybrid.drive.v[i:i+3])


def active_model(model,target,state):
    if state.anchor is None or state.failed:return model
    mm=model.mechanical;env=mm.cable_environment or e.Environment(mm.mechanical)
    attached=replace(env,springs=(*env.springs,e.Spring(e.Point('world',state.anchor),e.Point('hook'),0.,target.stiffness,target.damping)))
    return replace(model,mechanical=replace(mm,cable_environment=attached))


def load(model,target,state):
    if state.anchor is None or state.failed:return 0.
    x,v=hook(model,state)
    return float(np.linalg.norm(target.stiffness*(x-state.anchor)+target.damping*v))


def accounted(model,target,state):
    return h.accounted(active_model(model,target,state),state.hybrid)+state.fracture_heat


def step(model,target,state,dt,**commands):
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite interval')
    if not isinstance(target,Receiver):raise ValueError('Explicit receiver parameters')
    if state.failed and (not state.crossed or state.anchor is None):raise ValueError('Failure requires previous capture')
    if state.anchor is not None and (not state.crossed or np.shape(state.anchor)!=(3,) or not np.all(np.isfinite(state.anchor))):raise ValueError('Consistent finite anchor')
    if not np.isfinite(state.fracture_heat) or state.fracture_heat<0:raise ValueError('Nonnegative fracture ledger')
    end=state.hybrid.drive.time+dt
    for _ in range(4):
        remaining=min(dt,end-state.hybrid.drive.time)
        if remaining<=0:return state
        coupled=active_model(model,target,state)
        def trial(t):return replace(state,hybrid=h.step(coupled,state.hybrid,t,**commands))
        def event(s):
            if not state.crossed and float((hook(model,s)[0]-target.center)@target.normal)>=0:return 'plane'
            if state.anchor is not None and not state.failed and load(model,target,s)>target.capacity:return 'failure'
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
            position,_=hook(model,right);delta=position-target.center;radial=delta-np.dot(delta,target.normal)*np.asarray(target.normal);captured=np.linalg.norm(radial)<=target.aperture
            record.update(kind='capture' if captured else 'miss',radial_error=float(np.linalg.norm(radial)))
            state=replace(right,crossed=True,anchor=tuple(map(float,position)) if captured else None,events=(*state.events,record))
        else:
            position,_=hook(model,right);released=.5*target.stiffness*float((position-right.anchor)@(position-right.anchor))
            record.update(kind='receiver_failure',load=load(model,target,right),released_energy=released)
            state=replace(right,failed=True,fracture_heat=state.fracture_heat+released,events=(*state.events,record))
    raise RuntimeError('Receiver event budget exhausted')
