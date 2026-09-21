"""Powered motor unloading after finite-receiver brake application.

Exact locked coordinates with explicit capacity refusal; no clutch opening or
electrical isolation. All body/terminal motion remains in the physical plant.
"""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,carrier_person_backend as backend
from scripts import rotor_unload_adapter as control,person_event_continuation as hybrid
from scripts import rotating_locked_core as core,explicit_friction_phase as phase
from scripts import artifact_json,ale_port_checkpoint as checkpoint
from scripts import receiver_brake_trace as brake_trace

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--origin',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--brake-audit',type=Path);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    summary=json.loads((a.input/'summary.json').read_text());manifest=json.loads((a.input/'manifest.json').read_text());origin=json.loads(a.origin.read_text());cells=origin['cells']
    if summary.get('probe_passed') is not True or summary.get('cells')!=cells:p.error('Numerically passing same-mesh brake application required')
    timing=brake_trace.application_timing(manifest)
    for source in (a.design,a.origin):
        if manifest['sources'].get(str(source.resolve()))!=hashlib.sha256(source.read_bytes()).hexdigest():p.error('Brake parent must reference this exact design and original state')
    if 'profile' in manifest and a.brake_audit is None:p.error('Explicit-profile applications require their independent brake audit')
    if a.brake_audit is not None:
        audit=json.loads(a.brake_audit.read_text())
        if audit.get('passed') is not True:p.error('Passing independent brake audit required')
        for source in (*a.input.glob('*.json'),a.design,a.origin):
            if audit['sources'].get(str(source.resolve()))!=hashlib.sha256(source.read_bytes()).hexdigest():p.error('Brake audit must bind the exact input trace, design and origin')
    model,_=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    if json.loads(artifact_json.dumps(asdict(model)))!=origin['model']:p.error('Same physical model and original energy reference required')
    evaluate=inputs.receiver.evaluator(backend.evaluator());initial=np.array(origin['initial']);energy=evaluate(model,initial)[1]['accounted'];n=model.base.drive_size;b=model.base.person.size
    a.output.mkdir(parents=True);modules=(inputs,inputs.person_inputs,inputs.receiver,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,control,control.reference,hybrid,hybrid.interval,hybrid.interval.phase,hybrid.interval.geometry,hybrid.interval.jacobian,hybrid.interval.quadrature,hybrid.sync,core,phase)
    files=[Path(__file__),Path(brake_trace.__file__),Path('scripts/brake_capacity_profile.py'),a.design,a.origin,*a.input.glob('*.json'),Path('scripts/test_rotor_unload_adapter.py'),Path('scripts/test_receiver_brake_trace.py'),*[Path(m.__file__) for m in modules]];sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    if a.brake_audit is not None:sources[str(a.brake_audit.resolve())]=hashlib.sha256(a.brake_audit.read_bytes()).hexdigest()
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),duration_s=.15,capacity_Nm=150.,current_limit_A=100.,scope='Powered rotor unloading from actual finite-receiver brake-locked states; exact-state controller, same full physical model. No disconnection, electrical isolation, quiet-body claim or hardware qualification.')))
    cases=[]
    try:
        for tol in (1e-7,1e-8):
            parent=json.loads((a.input/f'{tol}.json').read_text());y=np.array(parent['samples'][-1]['physical']);t0=parent['samples'][-1]['time']
            if type(t0) not in (int,float) or not np.isfinite(t0) or abs(t0-timing['start']-timing['duration'])>1e-12 or len(parent['samples'])!=round(timing['duration']/timing['step']):raise ValueError('Complete declared brake application clock required')
            if parent['samples'][-1]['modes']!=[0,0]:raise ValueError('Both ports must already be locked')
            values=control.observation(model.base,y[:-1]);delta0=float(values[3]);current0=float(values[0])
            events=tuple({**e,**{k:tuple(e[k]) for k in ('ports','before','after','capacities')}} for e in parent['events'])
            state=hybrid.State(tuple(y),time=t0,modes=(0,0),numerical_defect=parent['numerical_defect'],projection_work=parent['projection_work'],events=events)
            def command(t,z):return control.command(model.base,np.asarray(z)[:-1],initial_delta=delta0,initial_current=current0,elapsed=max(0.,t-t0))[0]
            state=hybrid.command_boundary(model,state,mechanical=model.base.drive.mechanical,base=evaluate,duty=command(t0,y),caps=(150.,150.))
            if state.modes!=(0,0):raise ValueError('Unload command must retain both locks')
            rows=[];peak=[0.];maximum=np.zeros(2)
            def observed(m,z,*args,**kwargs):
                dy,row=evaluate(m,z,*args,**kwargs);peak[0]=max(peak[0],abs(row['current']));return dy,row
            for index in range(30):
                clock=state.time
                final,report=core.advance(model,state.physical,.005,mechanical=model.base.drive.mechanical,evaluate=observed,heat_indices=np.r_[np.arange(n-9,n),model.base.size-1,model.size-1],clutch=True,brake=True,caps=(150.,150.),duty_policy=lambda t,z:command(clock+t,z),maximum_step=.0005,tolerance=tol,method='Radau')
                maximum=np.maximum(maximum,report['maximum_load']);state=replace(state,physical=tuple(final),time=clock+.005,numerical_defect=state.numerical_defect+report['numerical_defect']);z=np.array(state.physical)
                _,actual=phase.evaluate(model,z,command(state.time,z),(150.,150.),mechanical=model.base.drive.mechanical,base=evaluate,friction_heat_indices=(n-2,n-1),modes=(0,0));values=control.observation(model.base,z[:-1])
                row=dict(time=state.time,physical=state.physical,modes=state.modes,current_A=float(values[0]),motor_rate_rad_s=float(values[1]),mesh_torque_Nm=float(actual['mesh_torque']),clutch_reaction_Nm=float(actual['port_forces'][0]),brake_reaction_Nm=float(actual['port_forces'][1]),person_speed=float(np.linalg.norm(z[n+b:n+b+3])),equipment_speed=float(np.linalg.norm(z[9:12])),energy_error=float(actual['accounted']+state.numerical_defect-state.projection_work-energy),numerical_defect=state.numerical_defect,projection_work=state.projection_work)
                rows.append(row);print(dict(tolerance=tol,time=state.time,current=row['current_A'],brake=row['brake_reaction_Nm'],person_speed=row['person_speed']),flush=True)
            result=dict(cells=cells,tolerance=tol,initial=y.tolist(),steps=rows,events=state.events,maximum_current_A=peak[0],maximum_load_Nm=maximum.tolist(),numerical_defect=state.numerical_defect,projection_work=state.projection_work)
            cases.append(result);(a.output/f'{tol}.json').write_text(artifact_json.dumps(result))
        temporal=max(float(np.max(abs(np.array(x['physical'])-z['physical']))) for x,z in zip(cases[0]['steps'],cases[1]['steps']))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_rotor_unload_adapter'))
        checks=dict(energy=max(abs(r['energy_error']) for c in cases for r in c['steps'])<1e-6,current=max(c['maximum_current_A'] for c in cases)<100.,capacity=max(max(c['maximum_load_Nm']) for c in cases)<150.,locked=all(r['physical'][15]==0. and r['physical'][17]==0. for c in cases for r in c['steps']),sampled_rotor_quiet=all(abs(r['current_A'])<1. and abs(r['motor_rate_rad_s'])<1. and abs(r['mesh_torque_Nm'])<1. for c in cases for r in c['steps'][-3:]),brake_takes_load=all(abs(c['steps'][-1]['brake_reaction_Nm'])>1. and abs(c['steps'][-1]['clutch_reaction_Nm'])<1. for c in cases),temporal=temporal<1e-4,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(probe_passed=all(checks.values()),checks=checks,temporal_full_state=temporal,tests_run=tests.testsRun,qualified=False,scope='One physical mesh, two integration tolerances, three endpoint rotor observations; not a continuous disconnect guard or isolated holding test.')
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(cases),last_state=asdict(state),completed_steps=rows)));raise
