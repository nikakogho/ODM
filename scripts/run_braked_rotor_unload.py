"""Continue a passed full brake ramp into powered rotor unloading.

No electrical isolation or clutch disconnection is authorized by this runner.
The actual cable, carrier, straps and articulated person remain in the plant.
"""
import argparse,hashlib,json,os,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import rotor_unload_adapter as control,person_event_continuation as hybrid
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    parent_summary=json.loads((a.input/'summary.json').read_text());parent_manifest=json.loads((a.input/'manifest.json').read_text())
    if parent_summary.get('passed') is not True or parent_manifest['limits']['duration_s']!=.05:p.error('Passed full 50ms brake application required')
    a.output.mkdir(parents=True)
    modules=(control,control.reference,hybrid,hybrid.interval,hybrid.interval.phase,hybrid.interval.geometry,hybrid.interval.jacobian,hybrid.interval.quadrature,hybrid.sync,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],*a.input.glob('*.json'),Path('scripts/test_rotor_unload_adapter.py')]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    limits=dict(duration_s=.15,clutch_Nm=150.,brake_Nm=150.,current_A=100.,energy_J=1e-6,quiet_current_A=1.,quiet_relative_motor_rad_s=1.,quiet_mesh_torque_Nm=1.,quiet_sample_span_s=.01,sample_spacing_s=.005)
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),limits=limits,numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},scope='Continuous brake-locked person/drive state with existing exact-state rotor unloading controller. Both friction ports retained; no disconnection, isolation, brake-only hold or hardware qualification.')))
    rows=[]
    try:
        evaluate=backend.evaluator();m,y,duty,_=fixture.initial(8);evaluate(m,y,duty)
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            parent=json.loads((a.input/f'{n}-{tol}.json').read_text());m,initial,_,_=fixture.initial(n)
            if parent['modes']!=[0,0]:raise ValueError('Output brake and clutch must already be locked')
            y=np.array(parent['final']);t0=parent['time'];values=control.observation(m,y);delta0=float(values[3]);current0=float(values[0])
            events=tuple({**event,**{key:tuple(event[key]) for key in ('ports','before','after','capacities')}} for event in parent['events'])
            state=hybrid.State(tuple(y),time=t0,modes=(0,0),numerical_defect=parent['numerical_defect'],projection_work=parent['projection_work'],events=events)
            energy=evaluate(m,initial)[1]['accounted'];peak=[0.];steps=[]
            def observed(model,z,*args,**kwargs):
                result=evaluate(model,z,*args,**kwargs);peak[0]=max(peak[0],abs(result[1]['current']));return result
            for index in range(30):
                state,report=hybrid.advance(m,state,.005,mechanical=m.drive.mechanical,base=observed,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),duty_policy=lambda t,z:control.command(m,z,initial_delta=delta0,initial_current=current0,elapsed=max(0.,t-t0))[0],capacity_policy=lambda t,z:(150.,150.),maximum_step=.0005,tolerance=tol,method='Radau')
                z=np.array(state.physical);actual=evaluate(m,z)[1];values=control.observation(m,z)
                row=dict(time=state.time,physical=state.physical,modes=state.modes,current_A=float(values[0]),motor_rate_rad_s=float(values[1]),mesh_torque_Nm=float(actual['mesh_torque']),person_position=z[m.drive_size:m.drive_size+3].tolist(),person_speed=float(np.linalg.norm(z[m.drive_size+m.person.size:m.drive_size+m.person.size+3])),energy_error=float(actual['accounted']+state.numerical_defect-state.projection_work-energy))
                steps.append(row);print(dict(cells=n,tolerance=tol,**{k:v for k,v in row.items() if k not in ('physical','person_position')}),flush=True)
            row=dict(cells=n,tolerance=tol,steps=steps,events=state.events,maximum_current_A=peak[0],numerical_defect=state.numerical_defect,projection_work=state.projection_work,initial=y.tolist(),final=state.physical,time=state.time,modes=state.modes)
            rows.append(row);(a.output/f'{n}-{tol}.json').write_text(artifact_json.dumps(row))
        temporal=max(float(np.max(abs(np.array(x['physical'])-z['physical']))) for x,z in zip(rows[1]['steps'],rows[2]['steps']))
        position=max(float(np.max(abs(np.array(x['person_position'])-z['person_position']))) for x,z in zip(rows[0]['steps'],rows[1]['steps']))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_rotor_unload_adapter'))
        checks=dict(energy=max(abs(s['energy_error']) for r in rows for s in r['steps'])<1e-6,current=max(r['maximum_current_A'] for r in rows)<100.,locked=all(s['modes']==(0,0) for r in rows for s in r['steps']),sampled_quiet=all(abs(s['current_A'])<1. and abs(s['motor_rate_rad_s'])<1. and abs(s['mesh_torque_Nm'])<1. for r in rows for s in r['steps'][-3:]),temporal=temporal<1e-4,spatial_position=position<1e-4,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,temporal_full_state=temporal,spatial_person_position_m=position,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
