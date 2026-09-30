"""Bounded general capacity/zero-slip joins for the N10 supported reference.

At capacity loss, advance the old constrained mode for an explicitly reported
tiny right bracket, then reselect using the actual thermal/pneumatic state.
This is a convergence-tested event approximation, not a zero-duration reset.
"""
from dataclasses import replace
from experiments import variational_electrical as d,variational_hybrid as h


def mode_name(modes):
    static=[i for i,k in enumerate(modes) if k==0]
    return 'both' if len(static)==2 else 'clutch' if static==[0] else 'brake' if static==[1] else 'free'


def transition(m,env,state,event,*,caps,fixed,request=0.,isolated=True,bracket_s=1e-8):
    if event not in ('clutch_capacity','brake_capacity','clutch_zero_slip','brake_zero_slip','clutch_activation','brake_activation'):raise ValueError('Explicit mechanical port event required')
    if not 0<bracket_s<=1e-7:raise ValueError('Bounded right-hand event bracket required')
    if state.modes is None:raise ValueError('Actual pre-event modes required')
    old=state.modes;start=state.drive.time;zeros=tuple(i for i,k in enumerate(old) if k==0)
    before=h.accounted(m,state)+env.potential(state.drive.q)
    if event.endswith(('_capacity','_activation')):
        state=h.trial(m,state,bracket_s,caps,request,isolated,'rk4',event_probe=True,environment=env,fixed=fixed)
        chosen=h.select(m,state.drive,caps,known_zero=zeros,exclude=(old,),environment=env,fixed=fixed)
        reason='capacity_activation' if event.endswith('_activation') else 'capacity'
    else:
        index=0 if event.startswith('clutch') else 1
        zeros=tuple(sorted(set((*zeros,index))))
        state=h.project(m,state,(index,),fixed)
        chosen=h.select(m,state.drive,caps,known_zero=zeros,environment=env,fixed=fixed)
        reason='zero_slip'
    state=replace(state,modes=chosen,drive=replace(state.drive,mode=mode_name(chosen)))
    record=dict(time=state.drive.time,bracket_start=start,bracket_end=state.drive.time,reason=reason,before=old,after=chosen)
    state=replace(state,events=(*state.events,record));d.validate(m,state.drive)
    error=h.accounted(m,state)+env.potential(state.drive.q)-before
    if abs(error)>1e-6:raise RuntimeError('Capacity event join energy gate failed')
    return state,dict(event=event,bracket_s=state.drive.time-start,energy_error_J=error,old_modes=old,new_modes=chosen)
