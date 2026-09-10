"""Continuous provisional spring launch / ideal receiver / powered transfer."""
import argparse,json,time,hashlib,sys
from dataclasses import asdict,replace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e,variational_capture as c,variational_ports as ports
from work.material_runtime import controller
from experiments import variational_supervisor as supervisor
from scripts import adaptive_trial
from simulation.src.odm_sim.r30_winding_inputs import reference


def sources():
    paths=list(Path('experiments').glob('*.py'))+[Path('work/material_runtime/controller.py'),Path('scripts/adaptive_trial.py'),Path('scripts/variational_dissipation.py'),Path('scripts/cable_bending.py'),Path('scripts/cable_self_contact.py'),Path('scripts/arrow_mass_solve.py'),Path('scripts/sparse_winding_mass.py'),Path('work/r11_self_contact.py')]+list(Path('simulation/src/odm_sim').rglob('*.py'))
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=1.);p.add_argument('--dt-scale',type=float,default=1.);p.add_argument('--cells',type=int,default=2);p.add_argument('--adaptive',action='store_true');p.add_argument('--tolerance',type=float,default=1e-8);p.add_argument('--strain-viscosity',type=float,default=0.);p.add_argument('--air-density',type=float,default=0.);p.add_argument('--bending-rigidity',type=float,default=0.);p.add_argument('--budget-seconds',type=float,default=600.);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    if not 0<a.duration<=4 or not 0<a.dt_scale<=1 or not 0<a.budget_seconds<=3600:p.error('Bounded inputs and runtime budget')
    a.output.mkdir(parents=True);manifest=sources();start=time.perf_counter()
    tolerances=adaptive_trial.Tolerances(absolute=a.tolerance,relative=a.tolerance);adaptive_statistics=dict(calls=0,rejected=0,accepted=0,smallest_step=1.)
    m=d.Model(w.Model(cells=a.cells,ea=6000.,dry_mass=40.,person_mass=120.,person_position=(-.15,-.2,.05),outlet=(0.,.2,.1)),d.electrical.from_inputs(reference()),'compiled')
    rest=float(np.linalg.norm(m.mechanical.person_position));springs=[]
    for x,y in ((-.15,.2),(.15,.2),(-.15,-.2),(.15,-.2)):
        springs.append(e.Spring(e.Point('upper',(x,y,0.)),e.Point('person',(x,y,0.)),rest,10000.,100.,'tension'))
    springs.extend((e.Spring(e.Point('upper'),e.Point('person'),.2,100000.,100.,'compression'),e.Spring(e.Point('world',m.mechanical.person_position),e.Point('person'),0.,10000.,100.),e.Spring(e.Point('upper',m.mechanical.outlet),e.Point('hook'),.6,1000.,0.,'compression')))
    base=e.Environment(m.mechanical,tuple(springs),e.dissipation.Parameters(air_density=a.air_density,strain_viscosity=a.strain_viscosity),e.bending.Parameters(a.bending_rigidity));receiver=c.Receiver();state=c.State(h.State(d.initial(m,length=.3)))
    params=controller.Parameters(approach_enabled=True);clock_params=supervisor.Parameters(params);clock=supervisor.State();control=clock.feedback;energy=c.accounted(m,base,receiver,state);frames=[];step=0;max_energy=0.;next_frame=0.
    def observe():
        q=np.array(state.hybrid.drive.q);v=np.array(state.hybrid.drive.v);_,_,_,points,_=w.kinematics(m.mechanical,q)
        tensions=m.mechanical.ea*np.maximum(0.,np.linalg.norm(np.diff(points,axis=0),axis=1)/(q[6]/m.mechanical.cells)-1.)
        return q,v,tensions
    def save_frame():
        q,v,tensions=observe();frames.append(dict(time=state.hybrid.drive.time,q=q.tolist(),v=v.tolist(),tension=tensions.tolist(),energy_error=c.accounted(m,base,receiver,state)-energy,captured=state.anchor is not None,failed=state.failed,mode=state.hybrid.modes,heat=state.hybrid.drive.environment_heat,phase=asdict(control)))
    save_frame()
    try:
        while state.hybrid.drive.time<a.duration-1e-12:
            if time.perf_counter()-start>a.budget_seconds:raise RuntimeError('Declared lifecycle investigation budget exceeded')
            q,v,tensions=observe();now=state.hybrid.drive.time;hook,hookv=c.hook(m,state);radius=float(ports.radius(m.mechanical,q[6]))
            capture=next((row['time'] for row in state.events if row['kind']=='capture'),None)
            clock=supervisor.update(clock_params,clock,time=now,capture_time=capture,tension=float(tensions[0]),payout_speed=float(v[6]),hook_speed=float(np.linalg.norm(hookv)),gear_line_speed=float(v[-1]*radius),remaining_distance=float((np.array(receiver.center)-hook)@receiver.normal),radius=radius)
            control=clock.feedback;command=dict(zip(('capacity','request','brake'),clock.held))
            dt=a.dt_scale*min(.0001,.04*q[6]/m.mechanical.cells/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(v[6])))
            dt=float(min(dt,a.duration-now,supervisor.step_limit(clock_params,clock,now)))
            advance=lambda state,dt:c.step(m,base,receiver,state,dt,request=command['request'],clutch_capacity=command['capacity'],brake_capacity=command['brake'])
            if a.adaptive:
                state,statistics=adaptive_trial.lifecycle_step(advance,state,dt,tolerances=tolerances)
                for key in ('calls','rejected','accepted'):adaptive_statistics[key]+=statistics[key]
                adaptive_statistics['smallest_step']=min(adaptive_statistics['smallest_step'],statistics['smallest_step'])
            else:state=advance(state,dt)
            step+=1;max_energy=max(max_energy,abs(c.accounted(m,base,receiver,state)-energy))
            if state.hybrid.drive.time>=next_frame:save_frame();next_frame+=.005
            if step%1000==0:print(dict(step=step,time=state.hybrid.drive.time,captured=state.anchor is not None,tension=float(tensions[0]),payout=q[6],elapsed=time.perf_counter()-start),flush=True)
        save_frame();report=dict(completed_horizon=True,source_unchanged=manifest==sources(),max_energy_error=max_energy,events=state.events,controller=asdict(control),steps=step,elapsed=time.perf_counter()-start,source_manifest=manifest,model=asdict(m),environment=asdict(base),receiver=asdict(receiver),final_state=asdict(state),controller_parameters=asdict(params),energy_reference=energy,scope='2-body supported-person fixture, soft EA6000N cable, ideal receiver, no gravity or anatomical harness contact; not full duty')
        report.update(supervisor=asdict(clock),controller_period=clock_params.period,dt_scale=a.dt_scale,adaptive=a.adaptive,adaptive_tolerances=asdict(tolerances),adaptive_statistics=adaptive_statistics,budget_seconds=a.budget_seconds)
        (a.output/'summary.json').write_text(json.dumps(report,indent=2));(a.output/'frames.json').write_text(json.dumps(frames));print({k:report[k] for k in ('completed_horizon','source_unchanged','max_energy_error','events','controller','steps','elapsed')})
    except Exception as error:
        failure=dict(completed_horizon=False,error=repr(error),time=state.hybrid.drive.time,steps=step,max_energy_error=max_energy,events=state.events,source_manifest=manifest,source_unchanged=manifest==sources(),final_state=asdict(state),model=asdict(m),environment=asdict(base),receiver=asdict(receiver),controller_parameters=asdict(params),controller=asdict(control),supervisor=asdict(clock),controller_period=clock_params.period,dt_scale=a.dt_scale,adaptive=a.adaptive,adaptive_tolerances=asdict(tolerances),adaptive_statistics=adaptive_statistics,energy_reference=energy)
        failure['budget_seconds']=a.budget_seconds
        (a.output/'failure.json').write_text(json.dumps(failure,indent=2));(a.output/'frames.json').write_text(json.dumps(frames));raise


if __name__=='__main__':main()
