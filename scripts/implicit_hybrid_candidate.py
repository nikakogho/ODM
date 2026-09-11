"""Experimental Radau interval solver under the existing friction event rules."""
from dataclasses import replace
import numpy as np
from experiments import variational_hybrid as reference,variational_ports as ports
from scripts import implicit_drive_trial as implicit

State=reference.State
Transition=reference.Transition
accounted=reference.accounted


def trial(m,s,dt,caps,request,isolated,tolerance,event_probe=False,environment=None):
    selected=s.modes;static=[i for i,x in enumerate(selected) if x==0];mode='both' if len(static)==2 else 'clutch' if static==[0] else 'brake' if static==[1] else 'free'
    def friction(q,v):
        force=np.zeros(m.mechanical.size);heat=np.zeros(2)
        for i,kind in enumerate(('clutch','brake')):
            if selected[i] not in (-1,1):continue
            incidence=ports.incidence(m.mechanical,q,kind);relative=float(incidence@v);roundoff=64*np.finfo(float).eps*np.sum(abs(incidence))*max(float(np.max(abs(v))),1e-30)
            if selected[i]*relative<-roundoff:raise Transition('zero_slip',(i,))
            force-=incidence*selected[i]*caps[i];heat[i]=caps[i]*max(0.,selected[i]*relative)
        return force,heat
    def friction_trial(q,v):
        # Smooth fixed-mode extension for Newton iterations only. Accepted
        # trajectories still use the physical sign/heat checks above.
        force=np.zeros(m.mechanical.size);heat=np.zeros(2)
        for i,kind in enumerate(('clutch','brake')):
            if selected[i] not in (-1,1):continue
            incidence=ports.incidence(m.mechanical,q,kind);force-=incidence*selected[i]*caps[i];heat[i]=caps[i]*selected[i]*float(incidence@v)
        return force,heat
    try:
        end,_=implicit.step(m,replace(s.drive,mode=mode),dt,request=request,clutch_capacity=caps[0],brake_capacity=caps[1],isolated=isolated,friction=friction,friction_trial=friction_trial,environment=environment,tolerance=tolerance,_event_probe=event_probe)
    except implicit.d.CapacityTransition:raise Transition('capacity')
    if not event_probe:reference.fixed_check(m,end,caps,selected,environment)
    return replace(s,drive=end)


def _step(m,s,dt,*,clutch_capacity=0.,brake_capacity=0.,request=0.,isolated=None,tolerance=1e-9,event_tolerance=1e-10,environment=None):
    reference.drive.validate(m,s.drive);reference.finite(dt,'step',positive=True);reference.finite(event_tolerance,'event tolerance',positive=True)
    for cap in (clutch_capacity,brake_capacity):reference.finite(cap,'capacity',nonnegative=True)
    caps=(clutch_capacity,brake_capacity);end_time=s.drive.time+dt;zeros=() if s.modes is None else tuple(i for i,x in enumerate(s.modes) if x==0);chosen=reference.select(m,s.drive,caps,known_zero=zeros,environment=environment)
    if s.modes is not None and chosen!=s.modes:s=replace(s,events=(*s.events,dict(time=s.drive.time,bracket_end=s.drive.time,reason='interval_reselection',before=s.modes,after=chosen)))
    s=replace(s,modes=chosen)
    for _ in range(32):
        remaining=min(dt,end_time-s.drive.time)
        if remaining<=0:return s
        try:return trial(m,s,remaining,caps,request,isolated,tolerance,environment=environment)
        except Transition as failure:
            low=0.;high=remaining;accepted=s;last=failure
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5):break
                mid=(low+high)/2
                try:accepted=trial(m,s,mid,caps,request,isolated,tolerance,environment=environment);low=mid
                except Transition as found:high=mid;last=found
            old=s.modes;zero={i for i,x in enumerate(old) if x==0}
            if last.reason=='zero_slip':zero.update(last.indices)
            if last.reason=='capacity':accepted=trial(m,accepted,high-low,caps,request,isolated,tolerance,event_probe=True,environment=environment)
            accepted=reference.project(m,accepted,tuple(sorted(zero)));selected=reference.select(m,accepted.drive,caps,known_zero=tuple(sorted(zero)),exclude=(old,) if last.reason=='capacity' else (),environment=environment)
            if selected==old and low<=event_tolerance:raise RuntimeError('Unresolved implicit zero-time mode transition')
            event=dict(time=accepted.drive.time,bracket_start=s.drive.time+low,bracket_end=s.drive.time+high,reason=last.reason,before=old,after=selected)
            s=replace(accepted,modes=selected,events=(*s.events,event))
    raise RuntimeError('Implicit hybrid event budget exhausted')


def step(m,s,dt,*,_depth=0,_budget=None,**commands):
    if _budget is None:_budget={'calls':0}
    _budget['calls']+=1
    if _budget['calls']>256:raise RuntimeError('Implicit interval refinement call budget exhausted')
    try:return _step(m,s,dt,**commands)
    except implicit.NumericalResolutionError:
        if _depth>=20 or dt/2<1e-14:raise
        left=step(m,s,dt/2,_depth=_depth+1,_budget=_budget,**commands)
        return step(m,left,dt/2,_depth=_depth+1,_budget=_budget,**commands)
