"""Finite brake application from residual receiver/person motion, not a quiet handover."""
import argparse,hashlib,json,sys
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_tracking_policy as control
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import person_event_continuation as hybrid,brake_capacity_profile as ramp
from scripts import artifact_json,ale_port_checkpoint as checkpoint
from scripts import rotating_locked_core as locked
from scripts import zero_capacity_brake_activation as activation

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--settling',type=Path,required=True);p.add_argument('--origin',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--brake-delay',type=float,default=0.);p.add_argument('--brake-rise',type=float,default=.05);p.add_argument('--duration',type=float,default=.05);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    try:profile=ramp.Profile(delay_s=a.brake_delay,rise_s=a.brake_rise);steps,delay_steps=ramp.schedule_steps(profile,a.duration)
    except ValueError as exc:p.error(str(exc))
    parent=json.loads(a.settling.read_text());origin=json.loads(a.origin.read_text());cells=parent['cells']
    if parent['checks'].get('sampled_tail_quiet') is not False or not all(v for k,v in parent['checks'].items() if k!='sampled_tail_quiet'):p.error('This branch requires a numerically passing but still-moving settling probe')
    if origin['cells']!=cells or not np.array_equal(origin['samples'][-1]['physical'],parent['initial']) or origin['numerical_defect']!=parent['initial_defect']:p.error('Exact saved parent chain required')
    model,_=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    if json.loads(artifact_json.dumps(asdict(model)))!=origin['model']:p.error('Exact model continuation required')
    _,initial,_,info=fixture.initial(cells);initial=np.r_[initial,0.];policy=control.build(model,initial,info['required_output_torque_Nm'])
    if not np.array_equal(initial,origin['initial']) or json.loads(artifact_json.dumps(asdict(policy)))!=origin['policy']:p.error('Exact physical reference and controller required')
    start=parent['samples'][-1]['time'];y=np.array(parent['samples'][-1]['physical']);n=model.base.drive_size;b=model.base.person.size
    if abs(start-1.5)>1e-12:p.error('Declared residual-motion boundary at 1.5 seconds')
    evaluate=inputs.receiver.evaluator(backend.evaluator());duty=control.command(policy,model,start,y)['duty']
    slip=hybrid.interval.phase.evaluate(model,y,duty,(150.,0.),mechanical=model.base.drive.mechanical,base=evaluate,friction_heat_indices=(n-2,n-1),modes=(0,2))[1]['slip'][1]
    if abs(slip)<1e-8:p.error('Explicitly moving reel required')
    a.output.mkdir(parents=True);modules=(inputs,inputs.person_inputs,inputs.receiver,control,control.person,control.cached,control.cached.cache,control.person.drive_control,control.person.drive_control.tracking,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,hybrid,hybrid.interval,hybrid.interval.phase,hybrid.interval.geometry,hybrid.interval.jacobian,hybrid.interval.quadrature,hybrid.sync,ramp)
    files=[Path(__file__),Path(locked.__file__),Path(activation.__file__),a.design,a.settling,a.origin,*[Path(m.__file__) for m in modules]];sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),start_s=start,step_s=.005,duration_s=a.duration,brake_rise_s=profile.rise_s,capacity_Nm=150.,profile=asdict(profile),scope='Explicit still-moving finite-receiver branch. Motor remains powered. Declared assumed delay/linear capacity ramp, not a measured actuator waveform or guaranteed time bound; no power-off transfer or hardware qualification.')))
    reference=evaluate(model,initial)[1]['accounted'];results=[]
    try:
        for tol in (1e-7,1e-8):
            state=hybrid.State(tuple(y),time=start,modes=(0,2 if delay_steps else (1 if slip>0 else -1)),numerical_defect=parent['numerical_defect']);rows=[];peak=[0.]
            def observed(m,z,*args,**kwargs):
                dy,row=evaluate(m,z,*args,**kwargs);peak[0]=max(peak[0],abs(row['current']));return dy,row
            for index in range(steps):
                if delay_steps and index==delay_steps:
                    state=activation.activate(model,state,mechanical=model.base.drive.mechanical,base=evaluate,duty=control.command(policy,model,state.time,np.array(state.physical))['duty'],clutch_Nm=profile.clutch_Nm)
                # A genuinely free brake during the entire delay, including its
                # endpoint. Activation is a separate zero-work boundary above.
                capacity=(lambda t,z:(profile.clutch_Nm,0.)) if index<delay_steps else (lambda t,z:profile.at(max(0.,t-start)))
                if state.modes==(0,0):
                    # This particular profile is monotone and state-independent.
                    # Its start capacity is a conservative bound throughout the
                    # interval; the core refuses any reaction above that bound.
                    clock=state.time;caps=profile.at(max(0.,clock-start))
                    final,report=locked.advance(model,state.physical,.005,mechanical=model.base.drive.mechanical,evaluate=observed,heat_indices=np.r_[np.arange(n-9,n),model.base.size-1,model.size-1],clutch=True,brake=True,caps=caps,duty_policy=lambda t,z:control.command(policy,model,clock+t,z)['duty'],maximum_step=.0005,tolerance=tol,method='Radau')
                    state=replace(state,physical=tuple(final),time=clock+.005,numerical_defect=state.numerical_defect+report['numerical_defect'])
                    report['route']='exact locked coordinates with conservative start capacity'
                else:
                    state,report=hybrid.advance(model,state,.005,mechanical=model.base.drive.mechanical,base=observed,heat_indices=np.r_[np.arange(n-9,n),model.base.size-1,model.size-1],friction_heat_indices=(n-2,n-1),duty_policy=lambda t,z:control.command(policy,model,t,z)['duty'],capacity_policy=capacity,maximum_step=.0005,tolerance=tol,method='Radau')
                    report['route']='event localization'
                physical=np.array(state.physical);energy=evaluate(model,physical)[1]['accounted']+state.numerical_defect-state.projection_work-reference
                row=dict(time=state.time,physical=state.physical,modes=state.modes,original_energy_error=energy,person_speed=float(np.linalg.norm(physical[n+b:n+b+3])),equipment_speed=float(np.linalg.norm(physical[9:12])),payout_speed=abs(float(physical[15])),numerical_defect=state.numerical_defect,projection_work=state.projection_work,report=report)
                rows.append(row);print(dict(tolerance=tol,time=state.time,modes=state.modes,person_speed=row['person_speed'],events=len(state.events)),flush=True)
            result=dict(tolerance=tol,initial=y.tolist(),samples=rows,events=state.events,numerical_defect=state.numerical_defect,projection_work=state.projection_work,maximum_current_A=peak[0],brake_heat_J=float(physical[n-1]-y[n-1]))
            results.append(result);(a.output/f'{tol}.json').write_text(artifact_json.dumps(result))
        temporal=max(float(np.max(abs(np.array(x['physical'])-z['physical']))) for x,z in zip(results[0]['samples'],results[1]['samples']))
        checks=dict(original_energy=max(abs(r['original_energy_error']) for c in results for r in c['samples'])<1e-6,current=max(c['maximum_current_A'] for c in results)<100.,brake_heat=all(c['brake_heat_J']>=0 for c in results),both_ports_locked=all(c['samples'][-1]['modes']==(0,0) for c in results),reel_stopped=all(c['samples'][-1]['payout_speed']<1e-10 for c in results),temporal=temporal<1e-4,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        summary=dict(probe_passed=all(checks.values()),checks=checks,cells=cells,temporal_full_state=temporal,qualified=False,scope=f'Same {cells}-cell parent and two integration tolerances; not spatial refinement, motor unloading, isolated holding or cessation of all body motion.')
        (a.output/'summary.json').write_text(artifact_json.dumps(summary));print(summary)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(results),last_completed_state=asdict(state),completed_steps=rows)));raise
