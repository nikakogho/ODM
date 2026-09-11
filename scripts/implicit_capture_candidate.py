"""Ideal receiver event wrapper for the unpromoted implicit hybrid candidate."""
from dataclasses import replace
import numpy as np
from experiments import variational_capture as c
from scripts import implicit_hybrid_candidate as h


def step(model,base,receiver,state,dt,**commands):
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite timestep')
    if base.mechanical!=model.mechanical:raise ValueError('Shared environment model')
    end=state.hybrid.drive.time+dt
    for _ in range(4):
        remaining=min(dt,end-state.hybrid.drive.time)
        if remaining<=0:return state
        env=c.environment(base,receiver,state)
        def trial(t):return replace(state,hybrid=h.step(model,state.hybrid,t,environment=env,**commands))
        def event(s):
            if not state.crossed and float((c.hook(model,s)[0]-receiver.center)@receiver.normal)>=0:return 'plane'
            if state.anchor is not None and not state.failed and c.load(model,receiver,s)>receiver.capacity:return 'failure'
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
            position,_=c.hook(model,right);delta=position-receiver.center;radial=delta-np.dot(delta,receiver.normal)*np.asarray(receiver.normal);captured=np.linalg.norm(radial)<=receiver.aperture
            record.update(kind='capture' if captured else 'miss',radial_error=float(np.linalg.norm(radial)));state=replace(right,crossed=True,anchor=tuple(map(float,position)) if captured else None,events=(*state.events,record))
        else:
            position,_=c.hook(model,right);released=.5*receiver.stiffness*float((position-right.anchor)@(position-right.anchor));record.update(kind='receiver_failure',load=c.load(model,receiver,right),released_energy=released);state=replace(right,failed=True,fracture_heat=state.fracture_heat+released,events=(*state.events,record))
    raise RuntimeError('Implicit receiver event budget exhausted')
