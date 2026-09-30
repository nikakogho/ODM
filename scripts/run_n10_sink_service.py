"""Declared regenerative supported service profile with explicit sink conditions.

Reuses the common plant, interval integrator, event joins and actual guards.
The historical 3 s service driver remains unchanged for source-bound receipts.
"""
import argparse
from dataclasses import asdict,replace
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scripts import run_n10_service as core,n10_service_schedule as timing,n10_stop_window as stop_window

CONDITIONS=('healthy','full_battery','full_open_dump','full_hot_dump')


def fixture(condition):
    if condition not in CONDITIONS:raise ValueError('Declared initial sink condition required')
    m,env,state,fixed,wear=core.fixture()
    m=replace(m,numerical_backend='compiled');s=state.drive
    if condition!='healthy':
        c=list(s.circuit);c[1]=c[2]=m.electrical.gear.circuit.full_voltage
        s=replace(s,circuit=tuple(c))
    if condition=='full_open_dump':s=replace(s,dump_state=replace(s.dump_state,fault='open'))
    if condition=='full_hot_dump':
        energy=list(s.thermal_energy)
        energy[3]=m.thermal.capacity_J_K[3]*(m.thermal.shutdown_K[3]+10.-m.thermal.ambient_K)
        s=replace(s,thermal_energy=tuple(energy),dump_state=replace(s.dump_state,thermal_tripped=True))
    core.d.validate(m,s)
    return m,env,replace(state,drive=s),fixed,wear


def sources():
    return {**core.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,timing.__file__,stop_window.__file__)}}


def thermal_offset(m,initial):
    # The common ledger counts generated heat once; stores/exports partition
    # it. An initially hot component contributes this CONSTANT offset, not a
    # second copy of evolving thermal stores. Preserve it for physical totals.
    return float(sum(core.d.thermal_balance(m,initial.drive)))


def run(output,*,condition='healthy',tolerance=1e-7,budget_s=1200.,end_s=None):
    profile=timing.Schedule(motion_duration_s=1.5,settle_s=.9);travel=.4
    end_s=profile.end if end_s is None else end_s
    if output.exists():raise ValueError('Fresh output required')
    if condition not in CONDITIONS or tolerance not in (1e-7,1e-8) or not 0<end_s<=profile.end or abs(end_s/.01-round(end_s/.01))>1e-8 or not 0<budget_s<=2400:
        raise ValueError('Declared sink-service configuration required')
    output.mkdir(parents=True);manifest=sources();began=time.perf_counter()
    m,env,state,fixed,wear=fixture(condition);initial=state
    initial_thermal_offset=thermal_offset(m,initial)
    energy=core.h.accounted(m,state)+env.potential(state.drive.q)+initial_thermal_offset;length=state.drive.q[6]
    motion=False;unload=False;isolated=False;isolation_length=None
    release_check=None;holding_check=None;stop_check=None;preload=None
    frames=[];samples=[];intervals=[];joins=[];isolation_checks=[];checkpoints=[]
    failure=None;terminal=None;last_progress=-1
    grid=np.arange(round(end_s/.01)+1)*.01
    def command(s):
        return profile.force(s,length=length,travel=travel,mass=m.mechanical.hook_mass+m.mechanical.density/2,
                             motion_authorized=motion,unload_authorized=unload)
    def record(kind,sample=None):
        actual=state if sample is None else sample
        row=dict(kind=kind,energy_error_J=core.h.accounted(m,actual)+env.potential(actual.drive.q)+initial_thermal_offset-energy,
                 **core.observe(m,actual,command))
        (frames if sample is None else samples).append(row)
        with (output/'observations.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(dict(channel='frames' if sample is None else 'samples',observation=row),allow_nan=False)+'\n')
    def checkpoint(name):
        s=state.drive
        schedule=[dict(time=0.,request=command(s),clutch_capacity=0. if isolated else 120.,brake_capacity=None,
            isolated=isolated,pneumatic_control=asdict(s.pneumatic_control),dump_fault=s.dump_state.fault,inverter_powered=s.inverter_state.powered)]
        payload=dict(runtime=core.restart.pack(m,env,state,schedule,dt=1e-6,energy_reference=energy-initial_thermal_offset),
            profile=asdict(profile),condition=condition,travel_m=travel,fixed=fixed,length=length,
            motion_authorized=motion,unload_authorized=unload,isolated=isolated,isolation_length=isolation_length,
            source_manifest=manifest,tolerance=tolerance,initial_thermal_offset_J=initial_thermal_offset,
            physical_energy_reference_J=energy)
        (output/(name+'.json')).write_text(core.restart.canonical(payload),encoding='utf-8');checkpoints.append(name)
    record('initial');record('sample',state);checkpoint('initial')
    boundaries=(profile.release,profile.motion_start,profile.motion_end,profile.motor_stop,profile.unload_start,profile.isolation_request)
    try:
        while state.drive.time<end_s-1e-12:
            now=state.drive.time
            if time.perf_counter()-began>budget_s:raise RuntimeError('Sink-service case review budget')
            if now>=profile.release-1e-12 and preload is None:
                y,rhs,_=core.d.interval(m,state.drive,request=command(state.drive),clutch_capacity=120.,brake_capacity=None,fixed=fixed,environment=env)
                rhs(y);preload=float(rhs.last_reactions.get('brake',float('inf')));checkpoint('preload')
                if abs(preload)>=5.:raise RuntimeError('Preload did not unload brake')
            if now>=profile.motion_start-1e-12 and release_check is None:
                release_check=core.guards.release_ready(m,state);motion=release_check['passed'];checkpoint('motion-start')
            if now>=profile.motor_stop-1e-12 and stop_check is None:
                stop_check=dict(position_error_m=state.drive.q[6]-length-(travel if motion else 0.),paid_speed_m_s=state.drive.v[6],payload_speed_m_s=state.drive.v[7],sampled_window_passed=stop_window.ready(samples,length+(travel if motion else 0.)));checkpoint('motor-stop')
                if not stop_check['sampled_window_passed'] or abs(stop_check['position_error_m'])>=.005 or max(abs(stop_check['paid_speed_m_s']),abs(stop_check['payload_speed_m_s']))>=.01:
                    raise RuntimeError('Motor stop unsettled; brake vent inhibited')
            if now>=profile.unload_start-1e-12 and holding_check is None:
                holding_check=core.guards.holding_ready(m,env,state,fixed);unload=holding_check['passed'];checkpoint('unload-start')
            if now>=profile.isolation_request-1e-12 and unload and not isolated:
                check=core.guards.isolation_ready(m,env,state,fixed);isolation_checks.append(dict(time_s=now,**check))
                if check['passed']:
                    isolated=True;isolation_length=state.drive.q[6];state=replace(state,drive=replace(state.drive,isolated=True));checkpoint('isolation')
            release=profile.release-1e-12<=now<profile.motor_stop-1e-12 and (release_check is None or motion)
            state=replace(state,drive=replace(state.drive,pneumatic_control=core.pneu.Control(release=release)))
            caps=(0. if isolated else 120.,None)
            end=min(end_s,now+.01,*[b for b in boundaries if b>now+1e-12])
            times=np.clip(grid[(grid>samples[-1]['time_s']+1e-12)&(grid>=now-1e-12)&(grid<=end+1e-12)]-now,0.,end-now)
            state,row=core.stiff.advance(m,env,state,end-now,fixed=fixed,command=command,clutch_capacity=caps[0],brake_capacity=None,
                isolated=isolated,tolerance=tolerance,maximum_step=.001,sample_times=times,on_sample=lambda s:record('sample',s))
            intervals.append(row);record(row['event'] or 'interval')
            if row['event']=='bus_overvoltage':terminal=row['event'];break
            if row['event'] and row['event'].startswith(('brake_','clutch_')):
                state,join=core.events.transition(m,env,state,row['event'],caps=caps,fixed=fixed,request=command(state.drive),isolated=isolated,bracket_s=1e-8 if tolerance==1e-7 else 5e-9)
                joins.append(join);record('after_'+row['event'])
            if state.drive.time<=now or len(intervals)>3500:raise RuntimeError('Physical progress/event-count gate')
            if abs(frames[-1]['energy_error_J'])>1e-5:raise RuntimeError('Global energy gate')
            if int(state.drive.time*2)!=last_progress:
                last_progress=int(state.drive.time*2);print(dict(condition=condition,time_s=state.drive.time,travel_m=state.drive.q[6]-length,bus_V=state.drive.circuit[1],elapsed_s=time.perf_counter()-began),flush=True)
    except Exception as error:failure=repr(error)
    checkpoint('final' if failure is None and terminal is None else 'failure')
    rows=frames+samples
    checks=dict(completed=failure is None and terminal is None and abs(state.drive.time-profile.end)<1e-10,
        complete_samples=core.complete_grid(samples,grid),preload=preload is not None and abs(preload)<5.,
        release=motion,holding=unload,isolated=isolated,motor_stop=stop_check is not None and stop_check['sampled_window_passed'],
        position=abs(state.drive.q[6]-length-travel)<.005,final_payload_speed=abs(state.drive.v[7])<.01,
        hold_drift=isolated and abs(state.drive.q[6]-isolation_length)<.001,
        energy=max(abs(r['energy_error_J']) for r in rows)<=1e-5,
        current=max((r['accepted_midpoint_peak_current_A'] for r in intervals),default=0.)<=100.,
        sources_unchanged=manifest==sources())
    c=m.electrical.gear.circuit
    result=dict(passed=all(checks.values()),checks=checks,failure=failure,terminal=terminal,
        condition=condition,profile=asdict(profile),travel_m=travel,tolerance=tolerance,
        duration_s=state.drive.time,requested_end_s=end_s,elapsed_s=time.perf_counter()-began,
        model=asdict(m),initial=asdict(initial),final=asdict(state),wear=wear,
        frames=frames,samples=samples,intervals=intervals,joins=joins,checkpoints=checkpoints,
        preload_Nm=preload,stop_check=stop_check,release_check=release_check,holding_check=holding_check,isolation_checks=isolation_checks,
        chemical_energy_used_J=.5*c.chemical_capacity*(initial.drive.circuit[2]**2-state.drive.circuit[2]**2),
        dump_heat_added_J=state.drive.circuit[6]-initial.drive.circuit[6],
        source_manifest=manifest,hardware_safe=False,initial_thermal_offset_J=initial_thermal_offset,initial_accounted_energy_J=energy,
        scope='0.4 m descent, 1.5 s reference, fixed-housing 120 kg one-cell supported bench. Provisional actuators/thermal data and ideal clutch; no free-wearer or hardware qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:result[k] for k in ('passed','checks','failure','terminal','duration_s','elapsed_s','chemical_energy_used_J','dump_heat_added_J')},flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--condition',choices=CONDITIONS,default='healthy');p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7)
    a=p.parse_args();raise SystemExit(0 if run(a.output,condition=a.condition,tolerance=a.tolerance)['passed'] else 1)
