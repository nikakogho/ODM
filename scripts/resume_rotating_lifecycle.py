"""Continue a source-bound lifecycle investigation, including controller state."""
import argparse,json,time,hashlib,sys
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e,variational_capture as c,variational_ports as ports
from experiments.run_rotating_lifecycle import sources
from scripts import variational_restart as contract
from work.material_runtime import controller
from experiments import variational_supervisor as supervisor
from scripts import adaptive_trial
from simulation.src.odm_sim.r30_winding_inputs import reference


def load(path):
    report=json.loads(path.read_text(),object_pairs_hook=contract.unique)
    if 'content_sha256' in report and contract.digest({k:v for k,v in report.items() if k!='content_sha256'})!=report['content_sha256']:raise ValueError('Continuation content digest mismatch')
    if report['source_manifest']!=sources():raise ValueError('Lifecycle source manifest mismatch')
    if 'supervisor' not in report or 'controller_period' not in report:raise ValueError('Complete fixed-clock supervisor state required')
    m=contract.restore(d.Model(w.Model(),d.electrical.from_inputs(reference())),report['model'])
    if report['environment'].get('mechanical')!=report['model']['mechanical']:raise ValueError('Environmental and mechanical parameter copies disagree')
    if set(report['environment'])!={'mechanical','springs','dissipation','bending','self_contact'}:raise ValueError('Complete environmental constitutive parameters required')
    springs=tuple(contract.restore(e.Spring(e.Point('upper'),e.Point('hook'),0.,0.),row) for row in report['environment']['springs']);base=e.Environment(m.mechanical,springs,contract.restore(e.dissipation.Parameters(),report['environment']['dissipation']),contract.restore(e.bending.Parameters(),report['environment']['bending']),contract.restore(e.self_contact.Parameters(),report['environment']['self_contact']))
    receiver=contract.restore(c.Receiver(),report['receiver']);raw=report['final_state'];raw_h=raw['hybrid'];drive=contract.restore(d.initial(m),raw_h['drive'])
    hybrid=h.State(drive,None if raw_h['modes'] is None else tuple(raw_h['modes']),raw_h['projection_work'],tuple({**row,'before':tuple(row['before']),'after':tuple(row['after'])} for row in raw_h['events']))
    state=c.State(hybrid,None if raw['anchor'] is None else tuple(raw['anchor']),raw['crossed'],raw['failed'],raw['fracture_heat'],tuple(raw['events']))
    if set(raw)!={'hybrid','anchor','crossed','failed','fracture_heat','events'} or type(state.crossed) is not bool or type(state.failed) is not bool:raise ValueError('Complete typed capture state required')
    if type(state.fracture_heat) not in (int,float) or not np.isfinite(state.fracture_heat) or state.fracture_heat<0:raise ValueError('Finite fracture ledger required')
    if state.anchor is not None and (len(state.anchor)!=3 or not np.all(np.isfinite(state.anchor)) or not state.crossed):raise ValueError('Finite captured anchor required')
    if state.anchor is None and (state.failed or state.fracture_heat):raise ValueError('Failure ledger without captured receiver')
    previous=-1.;kinds=[]
    for event in state.events:
        if not isinstance(event,dict) or event.get('kind') not in ('capture','miss','receiver_failure'):raise ValueError('Known receiver event required')
        for key in ('time','bracket_start','bracket_end'):
            if type(event.get(key)) not in (int,float) or not np.isfinite(event[key]):raise ValueError('Finite receiver event clock')
        if not 0<=event['bracket_start']<=event['time']<=event['bracket_end'] or not previous<=event['time']<=drive.time:raise ValueError('Receiver event ordering')
        previous=event['time'];kinds.append(event['kind'])
    expected=[] if not state.crossed else ['miss'] if state.anchor is None else ['capture','receiver_failure'] if state.failed else ['capture']
    if kinds!=expected:raise ValueError('Receiver topology and history disagree')
    params=contract.restore(controller.Parameters(),report['controller_parameters']);control=controller.State(**report['controller']);controller.validate(control,drive.time)
    raw_clock=report['supervisor']
    if set(raw_clock)!={'feedback','next_tick','held'}:raise ValueError('Complete supervisor fields required')
    clock=supervisor.State(controller.State(**raw_clock['feedback']),raw_clock['next_tick'],None if raw_clock['held'] is None else tuple(raw_clock['held']));clock_params=supervisor.Parameters(params,report['controller_period']);supervisor.validate(clock_params,clock,drive.time)
    if clock.feedback!=control:raise ValueError('Feedback state copies disagree')
    until_tick=clock.next_tick*clock_params.period-drive.time
    if not -1e-12<=until_tick<=clock_params.period+1e-12:raise ValueError('Supervisor tick outside current sample interval')
    # Round-trip validation of the complete hybrid portion, no zeroed ledgers.
    commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=drive.isolated)]
    contract.pack(m,base,hybrid,commands,dt=.0001,energy_reference=report['energy_reference'])
    return report,m,base,receiver,state,params,control


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--end',type=float,required=True);p.add_argument('--dt-scale',type=float);p.add_argument('--budget-seconds',type=float,default=600.);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    prior,m,base,receiver,state,params,control=load(a.input);start_time=state.hybrid.drive.time
    if a.dt_scale is None:a.dt_scale=prior['dt_scale']
    adaptive=prior.get('adaptive',False);tolerances=adaptive_trial.Tolerances(**prior.get('adaptive_tolerances',{}));adaptive_statistics=dict(calls=0,rejected=0,accepted=0,smallest_step=1.)
    raw_clock=prior['supervisor'];clock=supervisor.State(controller.State(**raw_clock['feedback']),raw_clock['next_tick'],None if raw_clock['held'] is None else tuple(raw_clock['held']))
    clock_params=supervisor.Parameters(params,prior['controller_period']);supervisor.validate(clock_params,clock,start_time)
    if clock.feedback!=control:raise ValueError('Controller state copies disagree')
    if not start_time<a.end<=start_time+3 or not 0<a.dt_scale<=1:p.error('Bounded continuation')
    if not 0<a.budget_seconds<=3600:p.error('Explicit bounded runtime budget')
    a.output.mkdir(parents=True);manifest=sources();started=time.perf_counter();frames=[];count=0;max_energy=prior['max_energy_error'];energy=prior['energy_reference'];next_frame=start_time
    def observe():
        q=np.array(state.hybrid.drive.q);v=np.array(state.hybrid.drive.v);points=w.kinematics(m.mechanical,q)[3]
        tensions=m.mechanical.ea*np.maximum(0.,np.linalg.norm(np.diff(points,axis=0),axis=1)/(q[6]/m.mechanical.cells)-1.)
        return q,v,tensions
    def frame():
        q,v,t=observe();return dict(time=state.hybrid.drive.time,q=q.tolist(),v=v.tolist(),tension=t.tolist(),energy_error=c.accounted(m,base,receiver,state)-energy,captured=state.anchor is not None,failed=state.failed,mode=state.hybrid.modes,heat=state.hybrid.drive.environment_heat,phase=asdict(control))
    frames.append(frame())
    next_checkpoint=start_time+.25
    def record(status,error=None):
        report={k:v for k,v in prior.items() if k!='content_sha256'}
        report.update(completed_horizon=status=='completed',status=status,source_unchanged=manifest==sources(),max_energy_error=max_energy,events=state.events,controller=asdict(control),supervisor=asdict(clock),steps=count,elapsed=time.perf_counter()-started,final_state=asdict(state),continuation_start=start_time,parent_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest(),runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),dt_scale=a.dt_scale,adaptive=adaptive,adaptive_tolerances=asdict(tolerances),adaptive_statistics=adaptive_statistics,budget_seconds=a.budget_seconds)
        if error is not None:report['error']=repr(error)
        report['content_sha256']=contract.digest(report)
        return report
    try:
        while state.hybrid.drive.time<a.end-1e-12:
            if time.perf_counter()-started>a.budget_seconds:raise RuntimeError('Explicit continuation runtime budget exceeded')
            q,v,tension=observe();now=state.hybrid.drive.time;hook,hookv=c.hook(m,state);radius=float(ports.radius(m.mechanical,q[6]));capture=next((row['time'] for row in state.events if row['kind']=='capture'),None)
            clock=supervisor.update(clock_params,clock,time=now,capture_time=capture,tension=float(tension[0]),payout_speed=float(v[6]),hook_speed=float(np.linalg.norm(hookv)),gear_line_speed=float(v[-1]*radius),remaining_distance=float((np.array(receiver.center)-hook)@receiver.normal),radius=radius)
            control=clock.feedback;command=dict(zip(('capacity','request','brake'),clock.held))
            dt=float(min(a.dt_scale*min(.0001,.04*q[6]/m.mechanical.cells/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(v[6]))),a.end-now,supervisor.step_limit(clock_params,clock,now)))
            advance=lambda state,dt:c.step(m,base,receiver,state,dt,request=command['request'],clutch_capacity=command['capacity'],brake_capacity=command['brake'])
            if adaptive:
                state,statistics=adaptive_trial.lifecycle_step(advance,state,dt,tolerances=tolerances)
                for key in ('calls','rejected','accepted'):adaptive_statistics[key]+=statistics[key]
                adaptive_statistics['smallest_step']=min(adaptive_statistics['smallest_step'],statistics['smallest_step'])
            else:state=advance(state,dt)
            count+=1;max_energy=max(max_energy,abs(c.accounted(m,base,receiver,state)-energy))
            if state.hybrid.drive.time>=next_frame:frames.append(frame());next_frame+=.005
            if state.hybrid.drive.time>=next_checkpoint:
                (a.output/f'checkpoint-{count:08d}.json').write_text(json.dumps(record('checkpoint'),indent=2));next_checkpoint+=.25
            if count%1000==0:print(dict(step=count,time=state.hybrid.drive.time,tension=float(tension[0]),hold=control.hold_time,elapsed=time.perf_counter()-started),flush=True)
        frames.append(frame());report=record('completed')
        (a.output/'summary.json').write_text(json.dumps(report,indent=2));(a.output/'frames.json').write_text(json.dumps(frames));print({k:report[k] for k in ('completed_horizon','source_unchanged','max_energy_error','events','controller','steps','elapsed')})
    except Exception as error:
        (a.output/'failure.json').write_text(json.dumps(record('failed',error),indent=2));(a.output/'frames.json').write_text(json.dumps(frames));raise


if __name__=='__main__':main()
