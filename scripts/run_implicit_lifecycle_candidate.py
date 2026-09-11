"""Source-bound continuous lifecycle candidate with Radau fixed-mode intervals."""
import argparse,json,sys,time,hashlib,os
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e,variational_capture as c,variational_ports as ports,variational_supervisor as supervisor
from work.material_runtime import controller
from scripts import implicit_capture_candidate as implicit
from simulation.src.odm_sim.r30_winding_inputs import reference


def sources():
    paths=list(Path('experiments').glob('*.py'))+list(Path('simulation/src/odm_sim').rglob('*.py'))
    paths+=[Path('scripts')/name for name in ('implicit_drive_trial.py','implicit_hybrid_candidate.py','implicit_capture_candidate.py','run_implicit_lifecycle_candidate.py','passive_heat_quadrature.py','variational_dissipation.py','cable_bending.py','cable_self_contact.py','arrow_mass_solve.py','sparse_winding_mass.py')]+[Path('work/material_runtime/controller.py'),Path('work/r11_self_contact.py')]
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def run(a):
    a.output.mkdir(parents=True);manifest=sources();started=time.perf_counter()
    m=d.Model(w.Model(cells=a.cells,ea=6000.,dry_mass=40.,person_mass=120.,person_position=(-.15,-.2,.05),outlet=(0.,.2,.1)),d.electrical.from_inputs(reference()),'compiled')
    rest=float(np.linalg.norm(m.mechanical.person_position));springs=[e.Spring(e.Point('upper',(x,y,0.)),e.Point('person',(x,y,0.)),rest,10000.,100.,'tension') for x,y in ((-.15,.2),(.15,.2),(-.15,-.2),(.15,-.2))]
    springs.extend((e.Spring(e.Point('upper'),e.Point('person'),.2,100000.,100.,'compression'),e.Spring(e.Point('world',m.mechanical.person_position),e.Point('person'),0.,10000.,100.),e.Spring(e.Point('upper',m.mechanical.outlet),e.Point('hook'),.6,1000.,0.,'compression')))
    base=e.Environment(m.mechanical,tuple(springs),e.dissipation.Parameters(air_density=0.,strain_viscosity=6.));receiver=c.Receiver();state=c.State(h.State(d.initial(m,length=.3)));params=controller.Parameters(approach_enabled=True);clock_params=supervisor.Parameters(params);clock=supervisor.State();energy=c.accounted(m,base,receiver,state);frames=[];steps=0;max_error=0.
    def observe():
        q=np.array(state.hybrid.drive.q);v=np.array(state.hybrid.drive.v);points=w.kinematics(m.mechanical,q)[3];tensions=m.mechanical.ea*np.maximum(0.,np.linalg.norm(np.diff(points,axis=0),axis=1)/(q[6]/m.mechanical.cells)-1.)
        return q,v,tensions
    def frame():
        q,v,tensions=observe();return dict(time=state.hybrid.drive.time,q=q.tolist(),v=v.tolist(),tension=tensions.tolist(),energy_error=c.accounted(m,base,receiver,state)-energy,captured=state.anchor is not None,failed=state.failed,mode=state.hybrid.modes)
    frames.append(frame())
    try:
        while state.hybrid.drive.time<a.duration-1e-12:
            if time.perf_counter()-started>a.budget:raise RuntimeError('Declared implicit lifecycle investigation budget exceeded')
            q,v,tensions=observe();now=state.hybrid.drive.time;hook,hookv=c.hook(m,state);radius=float(ports.radius(m.mechanical,q[6]));capture=next((event['time'] for event in state.events if event['kind']=='capture'),None)
            clock=supervisor.update(clock_params,clock,time=now,capture_time=capture,tension=float(tensions[0]),payout_speed=float(v[6]),hook_speed=float(np.linalg.norm(hookv)),gear_line_speed=float(v[-1]*radius),remaining_distance=float((np.array(receiver.center)-hook)@receiver.normal),radius=radius)
            capacity,request,brake=clock.held;dt=float(min(a.dt,a.duration-now,supervisor.step_limit(clock_params,clock,now)))
            state=implicit.step(m,base,receiver,state,dt,request=request,clutch_capacity=capacity,brake_capacity=brake,tolerance=a.tolerance);steps+=1;row=frame();max_error=max(max_error,abs(row['energy_error']))
            if steps%10==0:frames.append(row)
            if steps%100==0:print(dict(steps=steps,time=state.hybrid.drive.time,elapsed=time.perf_counter()-started,energy_error=max_error),flush=True)
        report=dict(completed_horizon=True)
    except Exception as error:report=dict(completed_horizon=False,error=repr(error))
    frames.append(frame());report.update(source_unchanged=manifest==sources(),source_manifest=manifest,model=asdict(m),environment=asdict(base),receiver=asdict(receiver),final_state=asdict(state),events=state.events,supervisor=asdict(clock),controller=asdict(clock.feedback),controller_parameters=asdict(params),controller_period=clock_params.period,energy_reference=energy,max_energy_error=max_error,steps=steps,elapsed=time.perf_counter()-started,method='Radau-candidate',tolerance=a.tolerance,outer_dt=a.dt,budget=a.budget,runtime_environment={key:os.environ.get(key) for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},scope='Unpromoted soft EA6000 N / 6 Ns / zero-gravity rigid-person lifecycle; not full duty')
    (a.output/('summary.json' if report['completed_horizon'] else 'failure.json')).write_text(json.dumps(report,indent=2));(a.output/'frames.json').write_text(json.dumps(frames));print({k:report[k] for k in ('completed_horizon','source_unchanged','max_energy_error','steps','elapsed')},flush=True)
    if not report['completed_horizon'] or not report['source_unchanged']:raise RuntimeError(report.get('error','Source changed'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--cells',type=int,default=4);p.add_argument('--duration',type=float,default=.02);p.add_argument('--dt',type=float,default=1e-4);p.add_argument('--tolerance',type=float,default=1e-9);p.add_argument('--budget',type=float,default=600.);a=p.parse_args()
    if a.output.exists() or not 0<a.duration<=1 or not 0<a.dt<=1e-4 or not 0<a.tolerance<=1e-6 or not 0<a.budget<=3600:p.error('Fresh output and bounded candidate inputs required')
    run(a)
