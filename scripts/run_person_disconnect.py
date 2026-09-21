"""Sampled guard, explicit ideal switching and isolated brake-only continuation.

Switching is an ideal scheduled command, not a finite clutch/contact model.
"""
import argparse,hashlib,json,os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import person_event_continuation as hybrid,rotor_unload_adapter as control
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import transfer_observation_guard as guard,artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--observations',choices=('exact','missing'),default='exact');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    parent_summary=json.loads((a.input/'summary.json').read_text())
    if parent_summary.get('passed') is not True:p.error('Passing unloaded-parent campaign required')
    a.output.mkdir(parents=True)
    modules=(hybrid,hybrid.interval,hybrid.interval.phase,hybrid.interval.geometry,hybrid.interval.jacobian,hybrid.interval.quadrature,hybrid.sync,control,control.reference,guard,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],*a.input.glob('*.json'),*[Path('scripts/'+s+'.py') for s in ('test_person_event_continuation','test_rotor_unload_adapter','test_transfer_observation_guard')]]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),observations=a.observations,numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},limits=dict(guard_window_s=.012,sample_s=.001,hold_s=.02,brake_Nm=150.,body_quiet_m_s=.001,energy_J=1e-6,current_A=100.),scope='Exact or missing sampled observations, followed only when eligible by ideal clutch opening plus battery disconnect/ESC isolation with snubber. Continuous actual person/drive state, assumed brake and geometry; not finite switch/contact dynamics or real safety certification.')))
    rows=[]
    try:
        evaluate=backend.evaluator();m,y,duty,_=fixture.initial(8);evaluate(m,y,duty)
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            parent=json.loads((a.input/f'{n}-{tol}.json').read_text());m,initial,_,_=fixture.initial(n)
            if parent['modes']!=[0,0]:raise ValueError('Brake-locked unloaded parent required')
            events=tuple({**e,**{k:tuple(e[k]) for k in ('ports','before','after','capacities')}} for e in parent['events'])
            state=hybrid.State(tuple(parent['final']),time=parent['time'],modes=(0,0),numerical_defect=parent['numerical_defect'],projection_work=parent['projection_work'],events=events)
            origin=parent['time']-.15;values=control.observation(m,parent['initial']);delta0=float(values[3]);current0=float(values[0]);reference=evaluate(m,initial)[1]['accounted']
            gs=guard.State(time=state.time);gp=guard.Parameters();samples=[];peak=[0.]
            def observed(model,z,*args,**kwargs):
                result=evaluate(model,z,*args,**kwargs);peak[0]=max(peak[0],abs(result[1]['current']));return result
            def record(phase,decision=None):
                z=np.array(state.physical);actual=evaluate(m,z)[1]
                samples.append(dict(time=state.time,phase=phase,physical=state.physical,modes=state.modes,decision=decision,person_position=z[m.drive_size:m.drive_size+3].tolist(),person_speed=float(np.linalg.norm(z[m.drive_size+m.person.size:m.drive_size+m.person.size+3])),energy_error=float(actual['accounted']+state.numerical_defect-state.projection_work-reference)))
            def advance(duration,duty_policy,caps,**switches):
                global state
                state,_=hybrid.advance(m,state,duration,mechanical=m.drive.mechanical,base=observed,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),duty_policy=duty_policy,capacity_policy=lambda t,z:caps,maximum_step=min(.0005,duration),tolerance=tol,method='Radau',**switches)
            for index in range(13):
                if index:advance(.001,lambda t,z:control.command(m,z,initial_delta=delta0,initial_current=current0,elapsed=max(0.,t-origin))[0],(150.,150.))
                z=np.array(state.physical);actual=evaluate(m,z)[1];values=control.observation(m,z)
                obs=None if a.observations=='missing' else guard.Observation(state.time,float(values[0]),float(values[1]),float(actual['mesh_torque']),0.,0.,0.)
                quiet=max(np.linalg.norm(z[9:12]),np.linalg.norm(z[m.drive_size+m.person.size:m.drive_size+m.person.size+3]))<.001
                gs,decision=guard.update(gp,gs,time=state.time,observation=obs,brake_confirmed=state.modes[1]==0 and bool(quiet));record('guard',decision)
            released=decision['allow_disconnect'];before=state.physical
            if released:
                state=hybrid.command_boundary(m,state,mechanical=m.drive.mechanical,base=evaluate,duty=0.,caps=(0.,150.),connected=False,isolated=True)
                if state.physical!=before:raise ValueError('Command boundary reset physical state')
                record('switch')
                for index in range(20):advance(.001,lambda t,z:0.,(0.,150.),connected=False,isolated=True);record('isolated_hold')
            result=dict(cells=n,tolerance=tol,released=released,samples=samples,events=state.events,maximum_current_A=peak[0],final=state.physical,time=state.time,modes=state.modes,numerical_defect=state.numerical_defect,projection_work=state.projection_work)
            rows.append(result);(a.output/f'{n}-{tol}.json').write_text(artifact_json.dumps(result));print(dict(cells=n,tolerance=tol,released=released,modes=state.modes,person_speed=samples[-1]['person_speed']),flush=True)
        temporal=max(float(np.max(abs(np.array(x['physical'])-z['physical']))) for x,z in zip(rows[1]['samples'],rows[2]['samples']))
        spatial=max(float(np.max(abs(np.array(x['person_position'])-z['person_position']))) for x,z in zip(rows[0]['samples'],rows[1]['samples']))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.'+s for s in ('test_person_event_continuation','test_rotor_unload_adapter','test_transfer_observation_guard')]))
        checks=dict(expected_decision=all(r['released']==(a.observations=='exact') for r in rows),expected_modes=all(r['modes']==((2,0) if a.observations=='exact' else (0,0)) for r in rows),energy=max(abs(s['energy_error']) for r in rows for s in r['samples'])<1e-6,current=max(r['maximum_current_A'] for r in rows)<100.,temporal=temporal<1e-4,spatial_position=spatial<1e-4,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,temporal_full_state=temporal,spatial_person_position_m=spatial,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
