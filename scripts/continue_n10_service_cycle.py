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
from scripts import run_n10_sink_service as source,n10_transfer_timing as transfer_timing,run_n10_conditioned_service as conditioned
from scripts import n10_absolute_schedule as absolute,n10_completed_parent_provenance as provenance
from scripts import n10_pi_control as pi
from scripts import n10_service_actuation as actuation,artifact_json
from scripts import n10_inactive_sampling as inactive_sampling
from scripts import n10_service_budget as service_budget

core=source.core


def progress(before,after,row,join,zero_count):
    if after>before:return 0
    if after==before and row['event'] in ('clutch_zero_slip','brake_zero_slip') and join is not None and join['old_modes']!=join['new_modes'] and zero_count<4:
        return zero_count+1
    raise RuntimeError('Physical clock/mode progress gate')


def sources():
    return {**source.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,transfer_timing.__file__,conditioned.__file__,absolute.__file__,provenance.__file__,pi.__file__,actuation.__file__,artifact_json.__file__,inactive_sampling.__file__,service_budget.__file__)}}


def load(checkpoint):
    raw=checkpoint.read_bytes();cp=json.loads(raw)
    historical=provenance.verify(cp['source_manifest'])
    if 'conditioned_variant' in cp:raise ValueError('Conditioned controller continuation requires explicit variant support')
    parent=json.loads((checkpoint.parent/'summary.json').read_bytes())
    if parent['source_manifest']!=cp['source_manifest']:raise ValueError('Matching parent/checkpoint source history required')
    if parent['passed'] is not True or not all(parent['checks'].values()) or parent['failure'] is not None or parent['terminal'] is not None:
        raise ValueError('Completed passing parent mission required')
    m,env,state,_,_,energy=core.restart.unpack(core.restart.canonical(cp['runtime']))
    if core.restart.canonical(asdict(state))!=core.restart.canonical(parent['final']):
        raise ValueError('Checkpoint must be the actual parent final state')
    old=absolute.Schedule(**cp['profile'])
    if not cp['isolated'] or not state.drive.isolated or abs(state.drive.time-cp.get('completion_time_s',old.end))>1e-10:
        raise ValueError('Completed isolated service endpoint required')
    if state.drive.bms_open or not state.drive.inverter_state.powered or not actuation.powered(m,state.drive):
        raise ValueError('No automatic recovery of power/BMS faults')
    if abs(energy+cp['initial_thermal_offset_J']-cp['physical_energy_reference_J'])>1e-8:
        raise ValueError('Unbroken physical energy reference required')
    return m,env,state,{**cp,'accepted_historical_controller_sources':historical},hashlib.sha256(raw).hexdigest()


def reengage(m,env,state,fixed):
    if not state.drive.isolated:raise ValueError('Actual isolated hold required')
    check=core.guards.isolation_ready(m,env,state,fixed)
    relative=float(core.d.ports.incidence(m.mechanical,np.array(state.drive.q),'clutch')@np.array(state.drive.v))
    check['checks']['engagement_speed']=abs(relative)<.001
    check['checks']['powered']=not state.drive.bms_open and state.drive.inverter_state.powered and actuation.powered(m,state.drive)
    check['passed']=all(check['checks'].values());check['relative_clutch_speed_rad_s']=relative
    if not check['passed']:raise ValueError('Guarded re-engagement unavailable: '+str(check))
    return replace(state,drive=replace(state.drive,isolated=False)),check


def run(checkpoint,output,*,travel=-.4,tolerance=1e-7,budget_s=1800.,initial_variant=None,controller='loss-inverse',caliper_bank=False,initial_charge_s=.2,release_wait_s=None,mechanical_jacobian='finite',inactive_batch_s=.01):
    began=time.perf_counter()
    if output.exists():raise ValueError('Fresh cycle output required')
    if travel not in (-.4,.4) or tolerance not in (1e-7,1e-8):
        raise ValueError('Declared cycle direction and numerical budget required')
    if controller not in ('loss-inverse','integral'):raise ValueError('Explicit controller candidate required')
    if type(caliper_bank) is not bool or (caliper_bank and (checkpoint is not None or initial_variant is not None or controller!='integral')):raise ValueError('Bank is a fresh integral-control configuration, never a changed running parent')
    budget_ceiling=service_budget.validate(budget_s,fresh_bank=caliper_bank,initial_charge_s=initial_charge_s,release_wait_s=release_wait_s)
    if mechanical_jacobian not in ('finite','fixed-bank') or inactive_batch_s not in (.01,.05):raise ValueError('Declared service numerical option required')
    if inactive_batch_s!=.01:raise ValueError('50 ms inactive batching is not qualified; retain 10 ms service intervals')
    if (mechanical_jacobian!='finite' or inactive_batch_s!=.01 or initial_charge_s!=.2 or release_wait_s is not None) and not caliper_bank:raise ValueError('New arming/numerical options require the fresh bank reference')
    # Validate user timing before the expensive physical initialization.
    absolute.Schedule(charge_before_release_s=initial_charge_s,release_wait_s=.2 if release_wait_s is None else release_wait_s)
    if checkpoint is not None:
        if initial_variant is not None:raise ValueError('No physical variant change across a running cycle')
        m,env,prior,cp,input_hash=load(checkpoint);fixed=tuple(cp['fixed'])
        state,engagement=reengage(m,env,prior,fixed)
        loss_fraction=cp.get('controller_loss_fraction',.06)
        initial_variant=cp.get('initial_variant')
    else:
        if initial_variant is None:
            m,env,state,fixed,wear=actuation.bank_fixture(source.fixture) if caliper_bank else source.fixture('healthy');initial_check=None;loss_fraction=.06
        else:
            (m,env,state,fixed,wear),initial_check=conditioned.fixture(initial_variant,source.fixture)
            if not initial_check['admissible_initial_brake_hold']:raise ValueError('Initial brake hold unavailable; retain initial-screen rejection')
            loss_fraction=conditioned.VARIANTS[initial_variant]['loss_fraction']
        prior=state;offset=source.thermal_offset(m,state)
        cp=dict(condition='healthy',initial_thermal_offset_J=offset,physical_energy_reference_J=core.h.accounted(m,state)+env.potential(state.drive.q)+offset,cycle_index=-1)
        input_hash=None;engagement=dict(initialization=True,initial_check=initial_check)
    profile=absolute.Schedule(start_s=state.drive.time,motion_duration_s=1.5,settle_s=.9,charge_before_release_s=initial_charge_s,release_wait_s=(1. if m.caliper_bank is not None else .2) if release_wait_s is None else release_wait_s)
    transfer=transfer_timing.Transfer(profile)
    output.mkdir(parents=True);manifest=sources();initial=state
    energy=cp['physical_energy_reference_J'];offset=cp['initial_thermal_offset_J'];length=state.drive.q[6]
    motion=False;unload=False;isolated=False;isolation_length=None
    preload=None;release_check=None;stop_check=None;holding_check=None
    frames=[];samples=[];intervals=[];joins=[];checkpoints=[];holding_checks=[];failure=None;terminal=None;last_progress=-1;zero_count=0
    grid=profile.start_s+np.arange(round((transfer.deadline-profile.start_s)/.01)+1)*.01
    parameters=pi.Parameters();memory=pi.Memory(profile.start_s);sample_index=0;controller_samples=[];unload_force=None
    acceleration_mass=pi.supported_inertia(m,state.drive.q) if controller=='integral' else None
    def command(s):
        mass=m.mechanical.hook_mass+m.mechanical.density/2
        if controller=='integral':return pi.command(parameters,memory,profile,s,length=length,travel=travel,mass=mass,
            motion_authorized=motion,unload_at=transfer.unload_at_s,unload_force=unload_force,acceleration_mass=acceleration_mass)
        return transfer.command(s,length=length,travel=travel,mass=mass,motion_authorized=motion,loss_fraction=loss_fraction)
    def record(kind,sample=None):
        actual=state if sample is None else sample
        row=dict(kind=kind,energy_error_J=core.h.accounted(m,actual)+env.potential(actual.drive.q)+offset-energy,**core.observe(m,actual,command))
        (frames if sample is None else samples).append(row)
        with (output/'observations.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(artifact_json.normalize(dict(channel='frames' if sample is None else 'samples',observation=row)),allow_nan=False)+'\n')
    def save(name):
        s=state.drive;schedule=[dict(time=0.,request=command(s),clutch_capacity=0. if isolated else 120.,brake_capacity=None,
            isolated=isolated,**actuation.commands(m,s),dump_fault=s.dump_state.fault,inverter_powered=s.inverter_state.powered)]
        saved=dict(runtime=core.restart.pack(m,env,state,schedule,dt=1e-6,energy_reference=energy-offset),
            profile=asdict(profile),condition=cp['condition'],travel_m=travel,fixed=fixed,length=length,
            motion_authorized=motion,unload_authorized=unload,isolated=isolated,isolation_length=isolation_length,
            source_manifest=manifest,tolerance=tolerance,initial_thermal_offset_J=offset,physical_energy_reference_J=energy,
            parent_checkpoint_sha256=input_hash,cycle_index=cp.get('cycle_index',0)+1,controller_loss_fraction=loss_fraction,
            initial_variant=initial_variant,transfer=asdict(transfer),completion_time_s=transfer.completion,
            controller=controller,controller_parameters=asdict(parameters) if controller=='integral' else None,
            controller_memory=asdict(memory) if controller=='integral' else None,controller_sample_index=sample_index,
            controller_unload_force_N=unload_force,
            controller_acceleration_mass_kg=acceleration_mass,
            mechanical_jacobian=mechanical_jacobian,inactive_batch_s=inactive_batch_s,
            review_budget_s=budget_s,review_budget_ceiling_s=budget_ceiling,
            accepted_historical_controller_sources=cp.get('accepted_historical_controller_sources',[]))
        (output/(name+'.json')).write_text(core.restart.canonical(saved),encoding='utf-8');checkpoints.append(name)
    record('initial' if checkpoint is None else 'reengaged');record('sample',state);save('initial')
    boundaries=(profile.release,profile.motion_start,profile.motion_end,profile.motor_stop,profile.unload_start,profile.isolation_request)
    preparation_s=0.
    try:
        # Compile the exact initial mechanical RHS without advancing or changing
        # state. Preparation still belongs to the total wall budget, but is not
        # an integration interval with a fictitious t=0 performance failure.
        prepare_began=time.perf_counter()
        y,physical,_=core.d.interval(m,state.drive,request=command(state.drive),clutch_capacity=120.,brake_capacity=None,fixed=fixed,environment=env)
        physical(y);preparation_s=time.perf_counter()-prepare_began
        while state.drive.time<transfer.completion-1e-12:
            now=state.drive.time
            if time.perf_counter()-began>budget_s:raise RuntimeError('Continuous cycle review budget')
            if controller=='integral' and now>=profile.start_s+sample_index*parameters.sample_s-1e-12:
                memory,sample_index,updates=inactive_sampling.ticks(parameters,memory,sample_index,profile,now,state.drive.q[6],samples,length=length,travel=travel,motion=motion)
                controller_samples.extend(asdict(row) for row in updates)
            if now>=profile.release-1e-12 and preload is None:
                y,rhs,_=core.d.interval(m,state.drive,request=command(state.drive),clutch_capacity=120.,brake_capacity=None,fixed=fixed,environment=env)
                rhs(y);preload=float(rhs.last_reactions.get('brake',float('inf')));save('preload')
                if abs(preload)>=5.:raise RuntimeError('Preload did not unload brake')
            if now>=profile.motion_start-1e-12 and release_check is None:
                release_check=core.guards.release_ready(m,state);motion=release_check['passed'];save('motion-start')
            if now>=profile.motor_stop-1e-12 and stop_check is None:
                stop_check=dict(position_error_m=state.drive.q[6]-length-(travel if motion else 0.),paid_speed_m_s=state.drive.v[6],payload_speed_m_s=state.drive.v[7],sampled_window_passed=source.stop_window.ready(samples,length+(travel if motion else 0.)));save('motor-stop')
                if not stop_check['sampled_window_passed']:raise RuntimeError('Motor stop unsettled; brake vent inhibited')
            if now>=profile.unload_start-1e-12 and not unload and now<=transfer.last_unload+1e-12:
                holding_check=core.guards.holding_ready(m,env,state,fixed);holding_checks.append(dict(time_s=now,**holding_check))
                before_unload=command(state.drive)
                transfer=transfer.authorize(now,holding_check['passed']);unload=transfer.unload_at_s is not None
                if unload and controller=='integral':unload_force=before_unload
                if len(holding_checks)==1:save('unload-start')
                if unload:save('unload-authorized')
            if now>=transfer.isolation_request-1e-12 and unload and not isolated:
                check=core.guards.isolation_ready(m,env,state,fixed)
                transfer=transfer.isolate(now,check['passed'])
                if transfer.isolated_at_s is not None:
                    isolated=True;isolation_length=state.drive.q[6];state=replace(state,drive=replace(state.drive,isolated=True));save('isolation')
            release=profile.release-1e-12<=now<profile.motor_stop-1e-12 and (release_check is None or motion)
            state=replace(state,drive=actuation.release(m,state.drive,release))
            batch=controller=='integral' and not motion and now<profile.motion_start-1e-12
            end=min(transfer.completion,now+(inactive_batch_s if batch else .01),*[b for b in (*boundaries,transfer.isolation_request) if b>now+1e-12])
            if controller=='integral' and not batch:end=min(end,profile.start_s+sample_index*parameters.sample_s)
            times=np.clip(grid[(grid>samples[-1]['time_s']+1e-12)&(grid>=now-1e-12)&(grid<=end+1e-12)]-now,0.,end-now)
            caps=(0. if isolated else 120.,None)
            state,row=core.stiff.advance(m,env,state,end-now,fixed=fixed,command=command,clutch_capacity=caps[0],brake_capacity=None,
                isolated=isolated,tolerance=tolerance,maximum_step=.001,sample_times=times,on_sample=lambda s:record('sample',s),mechanical_jacobian=mechanical_jacobian)
            intervals.append(row);record(row['event'] or 'interval')
            if row['event']=='bus_overvoltage' or (row['event'] and row['event'].startswith('bank_')):terminal=row['event'];break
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
    expected_grid=grid[grid<=state.drive.time+1e-12]
    checks=dict(completed=failure is None and terminal is None and isolated and abs(state.drive.time-transfer.completion)<1e-10,
        complete_samples=core.complete_grid(samples,expected_grid),preload=preload is not None and abs(preload)<5.,release=motion,holding=unload,isolated=isolated,
        motor_stop=stop_check is not None and stop_check['sampled_window_passed'],position=abs(state.drive.q[6]-length-travel)<.005,
        final_payload_speed=abs(state.drive.v[7])<.01,hold_drift=isolated and abs(state.drive.q[6]-isolation_length)<.001,
        full_hold_duration=isolated and state.drive.time-transfer.isolated_at_s>=profile.hold_s-1e-10,
        energy=max(abs(r['energy_error_J']) for r in rows)<=1e-5,current=max((r['accepted_midpoint_peak_current_A'] for r in intervals),default=0.)<=100.,sources_unchanged=manifest==sources())
    result=dict(passed=all(checks.values()),checks=checks,failure=failure,terminal=terminal,model=asdict(m),prior=asdict(prior),initial=asdict(initial),final=asdict(state),engagement=engagement,
        profile=asdict(profile),travel_m=travel,tolerance=tolerance,start_s=profile.start_s,end_s=state.drive.time,elapsed_s=time.perf_counter()-began,
        preparation_s=preparation_s,
        review_budget_s=budget_s,review_budget_ceiling_s=budget_ceiling,
        frames=frames,samples=samples,intervals=intervals,joins=joins,checkpoints=checkpoints,source_manifest=manifest,parent_checkpoint=None if checkpoint is None else str(checkpoint),parent_checkpoint_sha256=input_hash,
        transfer=asdict(transfer),holding_checks=holding_checks,initial_variant=initial_variant,controller_loss_fraction=loss_fraction,
        controller=controller,controller_parameters=asdict(parameters) if controller=='integral' else None,
        controller_memory=asdict(memory) if controller=='integral' else None,controller_samples=controller_samples,controller_unload_force_N=unload_force,
        controller_acceleration_mass_kg=acceleration_mass,
        mechanical_jacobian=mechanical_jacobian,inactive_batch_s=inactive_batch_s,
        initial_thermal_offset_J=offset,physical_energy_reference_J=energy,cycle_index=cp.get('cycle_index',0)+1,hardware_safe=False,
        accepted_historical_controller_sources=cp.get('accepted_historical_controller_sources',[]),
        scope='Guarded supported service cycle with actual transfer clocks. Existing checkpoint retains clock/stores; explicit fresh variant is a separate experiment. Ideal clutch, exact-state control; not endurance or hardware qualification.')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:result[k] for k in ('passed','checks','failure','terminal','start_s','end_s','elapsed_s')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path,nargs='?');p.add_argument('--output',type=Path,required=True);p.add_argument('--travel',type=float,choices=(-.4,.4),default=-.4);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);p.add_argument('--initial-variant',choices=conditioned.VARIANTS)
    p.add_argument('--controller',choices=('loss-inverse','integral'),default='loss-inverse')
    p.add_argument('--caliper-bank',action='store_true')
    a=p.parse_args();raise SystemExit(0 if run(a.checkpoint,a.output,travel=a.travel,tolerance=a.tolerance,initial_variant=a.initial_variant,controller=a.controller,caliper_bank=a.caliper_bank)['passed'] else 1)
