"""Continuous person/drive friction events with explicit command functions.

No persistent checkpoint schema yet. Functions must be pure and use absolute
simulation time; caller owns their parameter/state provenance.
"""
from dataclasses import dataclass,replace
import numpy as np
from scripts import phase_transition_interval as interval,ale_event_sync as sync


@dataclass(frozen=True)
class State:
    physical:tuple
    time:float=0.
    modes:tuple|None=None
    numerical_defect:float=0.
    projection_work:float=0.
    events:tuple=()


def advance(model,state,duration,*,mechanical,base,heat_indices,friction_heat_indices,duty_policy,capacity_policy,
            connected=True,isolated=False,dump=False,maximum_step=1e-5,tolerance=1e-9,method='DOP853'):
    if not isinstance(state,State) or not isinstance(state.physical,tuple) or not isinstance(state.events,tuple) or any(type(x) not in (int,float) or not np.isfinite(x) for x in (state.time,state.numerical_defect,state.projection_work)) or state.time<0:
        raise ValueError('Complete finite continuation state')
    if type(duration) not in (int,float) or not np.isfinite(duration) or not 0<duration<=.05 or not callable(duty_policy) or not callable(capacity_policy):
        raise ValueError('Bounded interval and pure absolute-time command functions')
    def valid_modes(modes):return isinstance(modes,tuple) and len(modes)==2 and all(type(x) is int and x in (-1,0,1,2) for x in modes)
    if state.modes is not None and not valid_modes(state.modes):raise ValueError('Explicit valid current modes')
    previous=-1.
    for record in state.events:
        if not isinstance(record,dict) or set(record)!={'time','kind','ports','before','after','projection_work','capacities'} or record['kind'] not in ('zero_slip','capacity') or not valid_modes(record['before']) or not valid_modes(record['after']):
            raise ValueError('Complete typed event history')
        if any(type(record[k]) not in (int,float) or not np.isfinite(record[k]) for k in ('time','projection_work')) or not 0<=record['time']<=state.time or record['time']<previous:
            raise ValueError('Finite ordered event clock and numerical work')
        if not isinstance(record['ports'],tuple) or not record['ports'] or len(set(record['ports']))!=len(record['ports']) or any(type(x) is not int or x not in (0,1) for x in record['ports']):raise ValueError('Valid event ports')
        if not isinstance(record['capacities'],tuple) or len(record['capacities'])!=2 or any(type(x) not in (int,float) or not np.isfinite(x) or x<0 for x in record['capacities']):raise ValueError('Finite event capacities')
        previous=record['time']
    if state.events and state.events[-1]['after']!=state.modes:raise ValueError('Current mode must match last event')
    switches=dict(connected=connected,isolated=isolated,dump=dump)
    def controls(t,y):return duty_policy(float(t),np.array(y,copy=True)),capacity_policy(float(t),np.array(y,copy=True))
    def accounted(s):return base(model,s.physical,**switches)[1]['accounted']+s.numerical_defect-s.projection_work
    before=accounted(state);end=state.time+duration;s=state
    duty,caps=controls(s.time,s.physical)
    base(model,s.physical,duty,caps,**switches)
    if s.modes is None:
        chosen=interval.phase.select(model,s.physical,duty,caps,mechanical=mechanical,base=base,**switches)
        s=replace(s,modes=chosen)
    for _ in range(16):
        remaining=end-s.time
        if remaining<=0:return s,dict(energy_error=accounted(s)-before)
        origin=s.time
        physical,report=interval.advance(model,s.physical,remaining,mechanical=mechanical,base=base,heat_indices=heat_indices,friction_heat_indices=friction_heat_indices,modes=s.modes,caps=caps,
            duty_policy=lambda t,y:duty_policy(origin+t,y),capacity_policy=lambda t,y:capacity_policy(origin+t,y),maximum_step=min(maximum_step,remaining),tolerance=tolerance,method=method,**switches)
        now=s.time+report['elapsed']
        if not report['events']:
            result=replace(s,physical=tuple(physical),time=end,numerical_defect=s.numerical_defect+report['numerical_defect'])
            return result,dict(energy_error=accounted(result)-before)
        if report['elapsed']<=0:raise RuntimeError('Unresolved zero-time event; no skipped interval')
        event=report['events'][0];ports=tuple(r['port'] for r in report['events'])
        constraints=tuple(sorted(set(i for i,mode in enumerate(s.modes) if mode==0)|set(ports if event['kind']=='zero_slip' else ())))
        work=0.
        if constraints:
            physical,correction=sync.synchronize(mechanical.carrier,physical,constraints);work=correction['projection_work']
        duty,caps=controls(now,physical)
        chosen=interval.phase.select(model,physical,duty,caps,mechanical=mechanical,base=base,known_zero=constraints,exclude=(s.modes,) if event['kind']=='capacity' else (),**switches)
        if chosen==s.modes:raise RuntimeError('Event did not resolve a new mode')
        record=dict(time=now,kind=event['kind'],ports=ports,before=s.modes,after=chosen,projection_work=work,capacities=tuple(caps))
        s=replace(s,physical=tuple(physical),time=now,modes=chosen,numerical_defect=s.numerical_defect+report['numerical_defect'],projection_work=s.projection_work+work,events=(*s.events,record))
    raise RuntimeError('Explicit person event budget exceeded')
