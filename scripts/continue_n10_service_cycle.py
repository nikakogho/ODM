"""One additional guarded cycle from an actual completed isolated hold.

Same plant/integrator; absolute clock and every physical store are retained.
The commanded clutch remains ideal. This is not physical clutch qualification.
"""
import argparse
from dataclasses import asdict,replace
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scripts import run_n10_sink_service as source

core=source.core


def progress(before,after,row,join,zero_count):
    if after>before:return 0
    if after==before and row['event'] in ('clutch_zero_slip','brake_zero_slip') and join is not None and join['old_modes']!=join['new_modes'] and zero_count<4:
        return zero_count+1
    raise RuntimeError('Physical clock/mode progress gate')


def sources():
    return {**source.sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def load(checkpoint):
    raw=checkpoint.read_bytes();cp=json.loads(raw)
    for name,digest in cp['source_manifest'].items():
        path=Path(name);path=path if path.is_absolute() else core.restart.ROOT/path
        if not path.resolve().is_relative_to(core.restart.ROOT) or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('Current source-bound physical checkpoint required')
    if 'conditioned_variant' in cp:raise ValueError('Conditioned controller continuation requires explicit variant support')
    parent=json.loads((checkpoint.parent/'summary.json').read_bytes())
    if parent['passed'] is not True or not all(parent['checks'].values()) or parent['failure'] is not None or parent['terminal'] is not None:
        raise ValueError('Completed passing parent mission required')
    m,env,state,_,_,energy=core.restart.unpack(core.restart.canonical(cp['runtime']))
    if core.restart.canonical(asdict(state))!=core.restart.canonical(parent['final']):
        raise ValueError('Checkpoint must be the actual parent final state')
    old=source.timing.Schedule(**cp['profile'])
    if not cp['isolated'] or not state.drive.isolated or abs(state.drive.time-old.end)>1e-10:
        raise ValueError('Completed isolated service endpoint required')
    if state.drive.bms_open or not state.drive.inverter_state.powered or not state.drive.pneumatic_control.powered:
        raise ValueError('No automatic recovery of power/BMS faults')
    if abs(energy+cp['initial_thermal_offset_J']-cp['physical_energy_reference_J'])>1e-8:
        raise ValueError('Unbroken physical energy reference required')
    return m,env,state,cp,hashlib.sha256(raw).hexdigest()


def reengage(m,env,state,fixed):
    if not state.drive.isolated:raise ValueError('Actual isolated hold required')
    check=core.guards.isolation_ready(m,env,state,fixed)
    relative=float(core.d.ports.incidence(m.mechanical,np.array(state.drive.q),'clutch')@np.array(state.drive.v))
    check['checks']['engagement_speed']=abs(relative)<.001
    check['checks']['powered']=not state.drive.bms_open and state.drive.inverter_state.powered and state.drive.pneumatic_control.powered
    check['passed']=all(check['checks'].values());check['relative_clutch_speed_rad_s']=relative
    if not check['passed']:raise ValueError('Guarded re-engagement unavailable: '+str(check))
    return replace(state,drive=replace(state.drive,isolated=False)),check


def run(checkpoint,output,*,travel=-.4,tolerance=1e-7,budget_s=1800.):
    if output.exists():raise ValueError('Fresh cycle output required')
    if travel not in (-.4,.4) or tolerance not in (1e-7,1e-8) or not 0<budget_s<=1800:
        raise ValueError('Declared cycle direction and numerical budget required')
    m,env,prior,cp,input_hash=load(checkpoint);fixed=tuple(cp['fixed'])
    state,engagement=reengage(m,env,prior,fixed)
    profile=source.timing.Schedule(start_s=state.drive.time,motion_duration_s=1.5,settle_s=.9)
    output.mkdir(parents=True);manifest=sources();began=time.perf_counter();initial=state
    energy=cp['physical_energy_reference_J'];offset=cp['initial_thermal_offset_J'];length=state.drive.q[6]
    motion=False;unload=False;isolated=False;isolation_length=None
    preload=None;release_check=None;stop_check=None;holding_check=None
    frames=[];samples=[];intervals=[];joins=[];checkpoints=[];failure=None;terminal=None;last_progress=-1;zero_count=0
    grid=profile.start_s+np.arange(round((profile.end-profile.start_s)/.01)+1)*.01
    def command(s):return profile.force(s,length=length,travel=travel,mass=m.mechanical.hook_mass+m.mechanical.density/2,
        motion_authorized=motion,unload_authorized=unload)
    def record(kind,sample=None):
        actual=state if sample is None else sample
        row=dict(kind=kind,energy_error_J=core.h.accounted(m,actual)+env.potential(actual.drive.q)+offset-energy,**core.observe(m,actual,command))
        (frames if sample is None else samples).append(row)
        with (output/'observations.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(dict(channel='frames' if sample is None else 'samples',observation=row),allow_nan=False)+'\n')
    def save(name):
        s=state.drive;schedule=[dict(time=0.,request=command(s),clutch_capacity=0. if isolated else 120.,brake_capacity=None,
            isolated=isolated,pneumatic_control=asdict(s.pneumatic_control),dump_fault=s.dump_state.fault,inverter_powered=s.inverter_state.powered)]
        saved=dict(runtime=core.restart.pack(m,env,state,schedule,dt=1e-6,energy_reference=energy-offset),
            profile=asdict(profile),condition=cp['condition'],travel_m=travel,fixed=fixed,length=length,
            motion_authorized=motion,unload_authorized=unload,isolated=isolated,isolation_length=isolation_length,
            source_manifest=manifest,tolerance=tolerance,initial_thermal_offset_J=offset,physical_energy_reference_J=energy,
            parent_checkpoint_sha256=input_hash,cycle_index=cp.get('cycle_index',0)+1)
        (output/(name+'.json')).write_text(core.restart.canonical(saved),encoding='utf-8');checkpoints.append(name)
    record('reengaged');record('sample',state);save('initial')
    boundaries=(profile.release,profile.motion_start,profile.motion_end,profile.motor_stop,profile.unload_start,profile.isolation_request)
    try:
        while state.drive.time<profile.end-1e-12:
            now=state.drive.time
            if time.perf_counter()-began>budget_s:raise RuntimeError('Continuous cycle review budget')
            if now>=profile.release-1e-12 and preload is None:
                y,rhs,_=core.d.interval(m,state.drive,request=command(state.drive),clutch_capacity=120.,brake_capacity=None,fixed=fixed,environment=env)
                rhs(y);preload=float(rhs.last_reactions.get('brake',float('inf')));save('preload')
                if abs(preload)>=5.:raise RuntimeError('Preload did not unload brake')
            if now>=profile.motion_start-1e-12 and release_check is None:
                release_check=core.guards.release_ready(m,state);motion=release_check['passed'];save('motion-start')
            if now>=profile.motor_stop-1e-12 and stop_check is None:
                stop_check=dict(position_error_m=state.drive.q[6]-length-(travel if motion else 0.),paid_speed_m_s=state.drive.v[6],payload_speed_m_s=state.drive.v[7],sampled_window_passed=source.stop_window.ready(samples,length+(travel if motion else 0.)));save('motor-stop')
                if not stop_check['sampled_window_passed']:raise RuntimeError('Motor stop unsettled; brake vent inhibited')
            if now>=profile.unload_start-1e-12 and holding_check is None:
                holding_check=core.guards.holding_ready(m,env,state,fixed);unload=holding_check['passed'];save('unload-start')
            if now>=profile.isolation_request-1e-12 and unload and not isolated:
                check=core.guards.isolation_ready(m,env,state,fixed)
                if check['passed']:
                    isolated=True;isolation_length=state.drive.q[6];state=replace(state,drive=replace(state.drive,isolated=True));save('isolation')
            release=profile.release-1e-12<=now<profile.motor_stop-1e-12 and (release_check is None or motion)
            state=replace(state,drive=replace(state.drive,pneumatic_control=replace(state.drive.pneumatic_control,release=release)))
            end=min(profile.end,now+.01,*[b for b in boundaries if b>now+1e-12])
            times=np.clip(grid[(grid>samples[-1]['time_s']+1e-12)&(grid>=now-1e-12)&(grid<=end+1e-12)]-now,0.,end-now)
            caps=(0. if isolated else 120.,None)
            state,row=core.stiff.advance(m,env,state,end-now,fixed=fixed,command=command,clutch_capacity=caps[0],brake_capacity=None,
                isolated=isolated,tolerance=tolerance,maximum_step=.001,sample_times=times,on_sample=lambda s:record('sample',s))
            intervals.append(row);record(row['event'] or 'interval')
            if row['event']=='bus_overvoltage':terminal=row['event'];break
            join=None
            if row['event'] and row['event'].startswith(('brake_','clutch_')):
                state,join=core.events.transition(m,env,state,row['event'],caps=caps,fixed=fixed,request=command(state.drive),isolated=isolated,bracket_s=1e-8 if tolerance==1e-7 else 5e-9)
                joins.append(join);record('after_'+row['event'])
            zero_count=progress(now,state.drive.time,row,join,zero_count)
            if len(intervals)>3500:raise RuntimeError('Physical event-count gate')
            if abs(frames[-1]['energy_error_J'])>1e-5:raise RuntimeError('Global energy gate')
            if int(state.drive.time*2)!=last_progress:
                last_progress=int(state.drive.time*2);print(dict(time_s=state.drive.time,travel_m=state.drive.q[6]-length,elapsed_s=time.perf_counter()-began),flush=True)
    except Exception as error:failure=repr(error)
    save('final' if failure is None and terminal is None else 'failure')
    rows=frames+samples
    checks=dict(completed=failure is None and terminal is None and abs(state.drive.time-profile.end)<1e-10,
        complete_samples=core.complete_grid(samples,grid),preload=preload is not None and abs(preload)<5.,release=motion,holding=unload,isolated=isolated,
        motor_stop=stop_check is not None and stop_check['sampled_window_passed'],position=abs(state.drive.q[6]-length-travel)<.005,
        final_payload_speed=abs(state.drive.v[7])<.01,hold_drift=isolated and abs(state.drive.q[6]-isolation_length)<.001,
        energy=max(abs(r['energy_error_J']) for r in rows)<=1e-5,current=max((r['accepted_midpoint_peak_current_A'] for r in intervals),default=0.)<=100.,sources_unchanged=manifest==sources())
    result=dict(passed=all(checks.values()),checks=checks,failure=failure,terminal=terminal,model=asdict(m),prior=asdict(prior),initial=asdict(initial),final=asdict(state),engagement=engagement,
        profile=asdict(profile),travel_m=travel,tolerance=tolerance,start_s=profile.start_s,end_s=state.drive.time,elapsed_s=time.perf_counter()-began,
        frames=frames,samples=samples,intervals=intervals,joins=joins,checkpoints=checkpoints,source_manifest=manifest,parent_checkpoint=str(checkpoint),parent_checkpoint_sha256=input_hash,
        initial_thermal_offset_J=offset,physical_energy_reference_J=energy,cycle_index=cp.get('cycle_index',0)+1,hardware_safe=False,
        scope='One additional supported service cycle, absolute clock and all stores preserved. Ideal re-engagement, exact-state control; not full endurance or hardware qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:result[k] for k in ('passed','checks','failure','terminal','start_s','end_s','elapsed_s')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--travel',type=float,choices=(-.4,.4),default=-.4);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7)
    a=p.parse_args();raise SystemExit(0 if run(a.checkpoint,a.output,travel=a.travel,tolerance=a.tolerance)['passed'] else 1)
