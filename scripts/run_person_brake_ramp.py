"""Bounded brake application continued from verified moving-person states.

This deliberately keeps the position controller powered. It tests finite brake
application, NOT a completed power-off handover or a real actuator certificate.
"""
import argparse,hashlib,json,os,sys,time,unittest
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import person_event_continuation as hybrid,brake_capacity_profile as ramp
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import person_tracking_policy as control,cached_person_command as command
from scripts import ale_port_checkpoint as checkpoint,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,choices=(.005,.05),default=.005);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    source=json.loads((a.input/'summary.json').read_text())
    if source.get('passed') is not True:p.error('A passing parent campaign is required')
    a.output.mkdir(parents=True)
    modules=(hybrid,hybrid.interval,hybrid.interval.phase,hybrid.interval.geometry,hybrid.interval.jacobian,hybrid.interval.quadrature,hybrid.sync,ramp,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,control,command,command.cache)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],*a.input.glob('*.json'),*[Path('scripts/'+s+'.py') for s in ('test_person_event_continuation','test_brake_capacity_profile','test_phase_policy','test_explicit_friction_phase')]]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    limits=dict(duration_s=a.duration,brake_rise_s=.05,brake_Nm=150.,clutch_Nm=150.,energy_J=1e-6,temporal_full_state=1e-4,spatial_person_position_m=1e-4,spatial_person_speed_m_s=1e-3,current_A=100.)
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),limits=limits,numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},scope='Same physical moving-person state, powered controller retained, declared interval of an assumed 50ms linear brake-capacity rise. Ideal anchor; no power-off hold or actuator qualification.')))
    rows=[]
    try:
        evaluate=backend.evaluator();m,y,duty,_=fixture.initial(8);evaluate(m,y,duty)
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            parent=json.loads((a.input/f'{n}-{tol}.json').read_text());m,initial,_,info=fixture.initial(n)
            if not np.array_equal(initial,parent['samples'][0]):raise ValueError('Parent initial model/geometry differs from the fixture')
            policy=control.build(m,initial,info['required_output_torque_Nm'])
            if json.loads(artifact_json.dumps(asdict(policy)))!=parent['policy']:raise ValueError('Parent controller parameters differ')
            t0=float(parent['rows'][-1]['time']);y=np.array(parent['samples'][-1]);duty=command.command(policy,m,t0,y)['duty']
            slip=hybrid.interval.phase.evaluate(m,y,duty,(150.,0.),mechanical=m.drive.mechanical,base=evaluate,friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=(0,2))[1]['slip'][1]
            if abs(slip)<1e-8:raise ValueError('This campaign requires an unambiguous moving reel')
            parent_defect=sum(r['report']['numerical_defect'] for r in parent['rows'])
            reference_energy=evaluate(m,initial)[1]['accounted']
            profile=ramp.Profile();state=hybrid.State(tuple(y),time=t0,modes=(0,1 if slip>0 else -1),numerical_defect=parent_defect)
            peak_current=[0.];steps=[];final=state;total_error=0.
            def observed(model,z,*args,**kwargs):
                result=evaluate(model,z,*args,**kwargs);peak_current[0]=max(peak_current[0],abs(result[1]['current']));return result
            for index in range(round(a.duration/.005)):
                final,report=hybrid.advance(m,final,.005,mechanical=m.drive.mechanical,base=observed,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),duty_policy=lambda t,z:command.command(policy,m,t,z)['duty'],capacity_policy=lambda t,z:profile.at(max(0.,t-t0)),maximum_step=.0005,tolerance=tol,method='Radau')
                total_error+=report['energy_error']
                global_error=evaluate(m,final.physical)[1]['accounted']+final.numerical_defect-final.projection_work-reference_energy
                steps.append(dict(time=final.time,physical=final.physical,modes=final.modes,energy_error=total_error,original_reference_energy_error=global_error))
                print(dict(cells=n,tolerance=tol,time=final.time,modes=final.modes,events=len(final.events),peak_current_A=peak_current[0]),flush=True)
            report=dict(energy_error=total_error,maximum_current_A=peak_current[0])
            row=dict(cells=n,tolerance=tol,initial=y.tolist(),final=list(final.physical),time=final.time,modes=final.modes,events=final.events,numerical_defect=final.numerical_defect,projection_work=final.projection_work,report=report,brake_heat_J=float(final.physical[m.drive_size-1]-y[m.drive_size-1]),body_heat_J=float(final.physical[-1]-y[-1]),person_position=list(final.physical[m.drive_size:m.drive_size+3]),person_velocity=list(final.physical[m.drive_size+m.person.size:m.drive_size+m.person.size+3]))
            row['steps']=steps;rows.append(row);(a.output/f'{n}-{tol}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('initial','final','steps')},flush=True)
        spatial_position=float(np.max(abs(np.array(rows[0]['person_position'])-rows[1]['person_position'])))
        spatial_speed=float(np.max(abs(np.array(rows[0]['person_velocity'])-rows[1]['person_velocity'])))
        temporal=max(float(np.max(abs(np.array(x['physical'])-z['physical']))) for x,z in zip(rows[1]['steps'],rows[2]['steps']))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.'+s for s in ('test_person_event_continuation','test_brake_capacity_profile','test_phase_policy','test_explicit_friction_phase')]))
        checks=dict(energy=max(abs(s['energy_error']) for r in rows for s in r['steps'])<1e-6,original_reference_energy=max(abs(s['original_reference_energy_error']) for r in rows for s in r['steps'])<1e-6,current=max(r['report']['maximum_current_A'] for r in rows)<100.,heat=all(r['brake_heat_J']>0 and r['body_heat_J']>=0 for r in rows),spatial_position=spatial_position<1e-4,spatial_speed=spatial_speed<1e-3,temporal=temporal<1e-4,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial_position_m=spatial_position,spatial_speed_m_s=spatial_speed,temporal_full_state=temporal,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
