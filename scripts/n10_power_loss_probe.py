"""Physical continuation from the service motion checkpoint with power faults.

This is a bounded diagnostic, not complete fault/repeated-duty qualification.
Control-power loss does not open the ideal mechanical clutch or erase current.
"""
import argparse
from dataclasses import asdict,replace
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scripts import run_n10_service as service


CASES=('control','pilot_loss','inverter_loss','combined_loss')


def inject(state,case):
    if case not in CASES:raise ValueError('Declared power-loss case required')
    s=state.drive
    pilot=case in ('pilot_loss','combined_loss')
    inverter=case in ('inverter_loss','combined_loss')
    return replace(state,drive=replace(s,
        pneumatic_control=replace(s.pneumatic_control,powered=not pilot),
        inverter_state=replace(s.inverter_state,powered=not inverter,diode_sign=0)))


def load(path):
    raw=path.read_bytes();saved=json.loads(raw)
    for name,digest in saved['source_manifest'].items():
        p=Path(name);p=p if p.is_absolute() else service.restart.ROOT/p
        if not p.resolve().is_relative_to(service.restart.ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError('Source-bound checkpoint required')
    m,env,state,_,_,_=service.restart.unpack(service.restart.canonical(saved['runtime']))
    if saved['scenario']!='nominal' or abs(state.drive.time-.4)>1e-12 or not saved['motion_authorized'] or saved['unload_authorized'] or saved['isolated']:
        raise ValueError('Nominal authorized motion-start checkpoint required')
    # The checkpoint precedes assigning the next interval control; request the
    # same release as the mission without changing any physical state.
    state=replace(state,drive=replace(state.drive,pneumatic_control=service.pneu.Control(release=True)))
    return m,env,state,saved,hashlib.sha256(raw).hexdigest()


def trip_pilot(state):
    return replace(state,drive=replace(state.drive,pneumatic_control=replace(state.drive.pneumatic_control,powered=False)))


def run(checkpoint,output,*,case='combined_loss',tolerance=1e-7,end_s=1.3,budget_s=600.,brake_trip_delay_s=None):
    if output.exists():raise ValueError('Fresh diagnostic output required')
    if case not in CASES or tolerance not in (1e-7,1e-8) or not .8<end_s<=1.5 or abs(end_s/.01-round(end_s/.01))>1e-10 or not 0<budget_s<=1200:
        raise ValueError('Declared bounded diagnostic settings required')
    if brake_trip_delay_s is not None and (case!='inverter_loss' or brake_trip_delay_s not in (.02,.1)):
        raise ValueError('Declared inverter-loss trip-delay sensitivity required')
    m,env,state,saved,input_hash=load(checkpoint)
    output.mkdir(parents=True);began=time.perf_counter();initial=state
    source={**service.sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    energy=service.h.accounted(m,state)+env.potential(state.drive.q)
    fixed=tuple(saved['fixed']);frames=[];samples=[];intervals=[];joins=[];injected=False;failure=None;terminal=None;fault_join=None;trip_join=None
    trip_at=None if brake_trip_delay_s is None else .8+brake_trip_delay_s
    boundaries=(.8,) if trip_at is None else (.8,trip_at)
    grid=.4+np.arange(round((end_s-.4)/.01)+1)*.01
    def command(s):
        # Powered control continues the original reference. A disabled inverter
        # physically ignores that request; pilot-only loss need not disable it.
        return service.policy.force(s,length=saved['length'],travel=saved['travel'],
            mass=m.mechanical.hook_mass+m.mechanical.density/2,motion_authorized=True,unload_authorized=False)
    def record(kind,sample=None):
        actual=state if sample is None else sample
        entry=dict(kind=kind,energy_error_J=service.h.accounted(m,actual)+env.potential(actual.drive.q)-energy,
                   **service.observe(m,actual,command))
        (frames if sample is None else samples).append(entry)
        with (output/'observations.jsonl').open('a',encoding='utf-8') as f:
            f.write(json.dumps(dict(channel='frames' if sample is None else 'samples',observation=entry),allow_nan=False)+'\n')
    record('initial');record('sample',state)
    try:
        while state.drive.time<end_s-1e-12:
            now=state.drive.time
            if time.perf_counter()-began>budget_s:raise RuntimeError('Declared power-loss probe review budget')
            if now>=.8-1e-12 and not injected:
                before=asdict(state);state=inject(state,case);injected=True
                fault_join=dict(time_s=now,before=before,after=asdict(state));record('fault_injected')
            if trip_at is not None and now>=trip_at-1e-12 and trip_join is None:
                before=asdict(state);state=trip_pilot(state)
                trip_join=dict(time_s=now,before=before,after=asdict(state));record('brake_trip')
            end=min(end_s,now+.01,*[b for b in boundaries if b>now+1e-12])
            times=np.clip(grid[(grid>samples[-1]['time_s']+1e-12)&(grid>=now-1e-12)&(grid<=end+1e-12)]-now,0.,end-now)
            state,row=service.stiff.advance(m,env,state,end-now,fixed=fixed,command=command,
                clutch_capacity=120.,brake_capacity=None,isolated=False,tolerance=tolerance,maximum_step=.001,
                sample_times=times,on_sample=lambda sample:record('sample',sample))
            intervals.append(row);record(row['event'] or 'interval')
            if row['event']=='bus_overvoltage':terminal=row['event'];break
            if row['event'] and row['event'].startswith(('brake_','clutch_')):
                state,join=service.events.transition(m,env,state,row['event'],caps=(120.,None),fixed=fixed,
                    request=command(state.drive),isolated=False,bracket_s=1e-8 if tolerance==1e-7 else 5e-9)
                joins.append(join);record('after_'+row['event'])
            if state.drive.time<=now or len(intervals)>1000:raise RuntimeError('Physical progress/event-count gate')
            if abs(frames[-1]['energy_error_J'])>1e-5:raise RuntimeError('Global energy gate')
    except Exception as error:failure=repr(error)
    report=dict(case=case,tolerance=tolerance,initial=asdict(initial),final=asdict(state),
        model=asdict(m),checkpoint=str(checkpoint),checkpoint_sha256=input_hash,
        injected=injected,fault_join=fault_join,brake_trip_delay_s=brake_trip_delay_s,brake_trip_join=trip_join,frames=frames,samples=samples,intervals=intervals,joins=joins,
        source_manifest=source,sources_unchanged=source=={**service.sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        failure=failure,terminal=terminal,elapsed_s=time.perf_counter()-began,
        complete_samples=service.complete_grid(samples,grid),
        completed=bool(failure is None and terminal is None and abs(state.drive.time-end_s)<1e-10 and service.complete_grid(samples,grid)),
        hardware_safe=False,scope='Supported point-load continuation from 0.4 s; fault at 0.8 s. Diagnostic actual power loss, not a complete mission or safety qualification.')
    (output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print({k:report[k] for k in ('case','completed','failure','terminal','elapsed_s','sources_unchanged')},flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=CASES,default='combined_loss');p.add_argument('--tolerance',type=float,default=1e-7);p.add_argument('--brake-trip-delay',type=float,choices=(.02,.1))
    a=p.parse_args();run(a.checkpoint,a.output,case=a.case,tolerance=a.tolerance,brake_trip_delay_s=a.brake_trip_delay)
