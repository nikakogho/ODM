"""Bounded rotating Coulomb event continuation; no persistent schema yet."""
from dataclasses import dataclass,replace
import numpy as np
from scripts import ale_port_event_interval as interval,ale_event_sync as sync


@dataclass(frozen=True)
class State:
    physical:tuple
    time:float=0.
    modes:tuple|None=None
    numerical_defect:float=0.
    projection_work:float=0.
    events:tuple=()
    controls:tuple|None=None


def initial(m,**kwargs):return State(tuple(interval.phase.current.initial(m,**kwargs)))


def validate(m,s):
    if not isinstance(s,State) or not isinstance(s.physical,tuple) or not isinstance(s.events,tuple) or any(type(x) not in (float,int) or not np.isfinite(x) for x in (s.time,s.numerical_defect,s.projection_work)) or s.time<0:raise ValueError('Complete finite hybrid state')
    def modes(x):return isinstance(x,tuple) and len(x)==2 and all(type(v) is int and v in (-1,0,1,2) for v in x)
    if s.modes is not None and not modes(s.modes):raise ValueError('Known current modes')
    if s.controls is not None and (not isinstance(s.controls,tuple) or len(s.controls)!=6 or any(type(x) not in (float,int) or not np.isfinite(x) for x in s.controls[:3]) or not -1<=s.controls[0]<=1 or min(s.controls[1:3])<0 or any(type(x) is not bool for x in s.controls[3:])):raise ValueError('Typed prior controls')
    previous=-1.
    for event in s.events:
        if not isinstance(event,dict) or set(event)!={'time','kind','ports','before','after','projection_work'} or event['kind'] not in ('command','capacity','zero_slip') or not modes(event['before']) or not modes(event['after']) or not isinstance(event['ports'],tuple) or any(type(x) is not int or x not in (0,1) for x in event['ports']) or any(type(event[x]) not in (float,int) or not np.isfinite(event[x]) for x in ('time','projection_work')) or not 0<=event['time']<=s.time or event['time']<previous:raise ValueError('Complete ordered event records')
        previous=event['time']
    interval.phase.current.evaluate(m,s.physical)


def accounted(m,s):return interval.phase.current.evaluate(m,s.physical)[1]['accounted']+s.numerical_defect-s.projection_work


def advance(m,s,duration,*,duty=0.,caps=(0.,0.),connected=True,isolated=False,dump=False,maximum_step=1e-5,tolerance=1e-9,method='DOP853'):
    validate(m,s)
    if type(duration) not in (int,float) or not np.isfinite(duration) or not 0<duration<=.05:raise ValueError('Bounded positive hybrid interval')
    # Validate controls through the public instantaneous interface before
    # comparing them to the previous command; no implicit topology changes.
    interval.phase.current.evaluate(m,s.physical,duty,caps,connected=connected,isolated=isolated,dump=dump)
    controls=(duty,*caps,connected,isolated,dump);switches=dict(connected=connected,isolated=isolated,dump=dump)
    before=accounted(m,s);end=s.time+duration
    if s.modes is None or controls!=s.controls:
        chosen=interval.phase.select(m,s.physical,duty,caps,**switches)
        events=s.events
        if s.modes is not None and chosen!=s.modes:events=(*events,dict(time=s.time,kind='command',ports=(),before=s.modes,after=chosen,projection_work=0.))
        s=replace(s,modes=chosen,controls=controls,events=events)
    for _ in range(16):
        remaining=end-s.time
        if remaining<=0:validate(m,s);return s,dict(energy_error=accounted(m,s)-before)
        physical,report=interval.advance(m,s.physical,remaining,modes=s.modes,caps=caps,duty=duty,maximum_step=min(maximum_step,remaining),tolerance=tolerance,method=method,**switches)
        elapsed=report['elapsed'];event_time=s.time+elapsed
        if not report['events']:
            result=replace(s,physical=tuple(physical),time=end,numerical_defect=s.numerical_defect+report['numerical_defect']);validate(m,result)
            return result,dict(energy_error=accounted(m,result)-before)
        if elapsed<=0:raise RuntimeError('Zero-time event needs explicit resolution, not a skipped interval')
        event=report['events'][0];ports=tuple(x['port'] for x in report['events']);constraints=tuple(sorted(set(i for i,mode in enumerate(s.modes) if mode==0)|set(ports if event['kind']=='zero_slip' else ())))
        work=0.
        if constraints:physical,correction=sync.synchronize(m.mechanical.carrier,physical,constraints);work=correction['projection_work']
        excluded=(s.modes,) if event['kind']=='capacity' else ()
        chosen=interval.phase.select(m,physical,duty,caps,known_zero=constraints,exclude=excluded,**switches)
        if chosen==s.modes:raise RuntimeError('Located event did not resolve a new admissible mode')
        record=dict(time=event_time,kind=event['kind'],ports=ports,before=s.modes,after=chosen,projection_work=work)
        s=replace(s,physical=tuple(physical),time=event_time,modes=chosen,numerical_defect=s.numerical_defect+report['numerical_defect'],projection_work=s.projection_work+work,events=(*s.events,record))
    raise RuntimeError('Declared rotating hybrid event budget exceeded')
