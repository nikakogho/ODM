"""Parameter-file-driven explicit adaptive lifecycle with named traction input."""
import argparse,json,time,sys,hashlib
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scripts import rigid_lifecycle_inputs as inputs,cable_observation as observation,adaptive_trial,load_path_diagnostics,body_hold_guard
from experiments import variational_capture as c,variational_hybrid as h,variational_supervisor as supervisor,variational_ports as ports
from experiments.run_rotating_lifecycle import sources as legacy_sources


def sources():
    files=[Path(__file__),Path(inputs.__file__),Path(observation.__file__),Path(inputs.contract.__file__),Path(load_path_diagnostics.__file__),Path(body_hold_guard.__file__)]
    return {**legacy_sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}


def run(path,output,budget):
    raw=path.read_bytes();m,env,receiver,start,clock_params,tolerances,doc=inputs.parse(raw);state=c.State(h.State(start));clock=supervisor.State();energy=c.accounted(m,env,receiver,state);manifest=sources();began=time.perf_counter();frames=[];count=0;maximum_error=0.;output.mkdir(parents=True)
    guard_params=body_hold_guard.Parameters(**doc['body_hold']) if 'body_hold' in doc else None
    def eligibility(traction):
        if guard_params is None:return dict(allow_hold=True,reasons=[],scope='Legacy reel-only hold entry; no body guard')
        s=state.hybrid.drive;motion=load_path_diagnostics.observe(m.mechanical,s.q,s.v,float(traction[0]))
        return body_hold_guard.assess(guard_params,time=s.time,sampled_at=s.time,linear_speeds=motion['body_linear_speeds_m_s'],angular_speeds=motion['body_angular_speeds_rad_s'])
    def observe():
        rows=observation.tension(m.mechanical,state.hybrid.drive.q,state.hybrid.drive.v,env.dissipation.strain_viscosity);key='elastic' if doc['observer']=='elastic' else 'total';return rows,np.array([r[key] for r in rows])
    def frame():
        rows,traction=observe();s=state.hybrid.drive;return dict(time=s.time,q=s.q,v=s.v,circuit=s.circuit,traction=rows,controller_tension=traction.tolist(),body_motion=load_path_diagnostics.observe(m.mechanical,s.q,s.v,float(traction[0])),hold_eligibility=eligibility(traction),phase=asdict(clock.feedback),captured=state.anchor is not None,failed=state.failed,energy_error=c.accounted(m,env,receiver,state)-energy)
    frames.append(frame());next_frame=.005
    try:
        while state.hybrid.drive.time<doc['duration']-1e-12:
            if time.perf_counter()-began>budget:raise RuntimeError('Declared configured lifecycle budget')
            now=state.hybrid.drive.time;q=np.asarray(state.hybrid.drive.q);v=np.asarray(state.hybrid.drive.v);_,traction=observe();hook,hookv=c.hook(m,state);radius=float(ports.radius(m.mechanical,q[6]));capture=next((e['time'] for e in state.events if e['kind']=='capture'),None)
            clock=supervisor.update(clock_params,clock,time=now,capture_time=capture,tension=float(traction[0]),payout_speed=float(v[6]),hook_speed=float(np.linalg.norm(hookv)),gear_line_speed=float(v[-1]*radius),remaining_distance=float((np.array(receiver.center)-hook)@receiver.normal),radius=radius,allow_hold=eligibility(traction)['allow_hold']);capacity,request,brake=clock.held
            dt=float(min(doc['dt_scale']*min(.0001,.04*q[6]/m.mechanical.cells/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(v[6]))),doc['duration']-now,supervisor.step_limit(clock_params,clock,now)))
            state,_=adaptive_trial.lifecycle_step(lambda s,t:c.step(m,env,receiver,s,t,request=request,clutch_capacity=capacity,brake_capacity=brake),state,dt,tolerances=tolerances);count+=1;maximum_error=max(maximum_error,abs(c.accounted(m,env,receiver,state)-energy))
            if state.hybrid.drive.time>=next_frame:frames.append(frame());next_frame+=.005
            if count%2000==0:print(dict(steps=count,time=state.hybrid.drive.time,hold=clock.feedback.hold_time,elapsed=time.perf_counter()-began),flush=True)
        report=dict(completed_horizon=True)
    except Exception as error:report=dict(completed_horizon=False,error=repr(error))
    frames.append(frame());report.update(input_document=doc,input_sha256=hashlib.sha256(raw).hexdigest(),source_manifest=manifest,sources_unchanged=manifest==sources(),final_state=asdict(state),supervisor=asdict(clock),energy_reference=energy,max_energy_error=maximum_error,steps=count,elapsed=time.perf_counter()-began,budget=budget,scope='Configured provisional rigid lifecycle; local traction is not a calibrated drum sensor')
    (output/('summary.json' if report['completed_horizon'] else 'failure.json')).write_text(json.dumps(report,indent=2));(output/'frames.json').write_text(json.dumps(frames));print({k:report[k] for k in ('completed_horizon','sources_unchanged','max_energy_error','steps','elapsed')});print(asdict(clock.feedback))
    if not report['completed_horizon'] or not report['sources_unchanged']:raise RuntimeError(report.get('error','Sources changed'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--budget',type=float,default=1200.);a=p.parse_args()
    if a.output.exists() or not 0<a.budget<=3600:p.error('Fresh output and bounded runtime')
    run(a.input,a.output,a.budget)
