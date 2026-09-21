"""Exact-state finite-receiver guard window, with isolation only if eligible.

Sampled translation-speed gate is the existing development criterion, not a
measured injury threshold or an angular-motion gate. Locked coordinates retain
the free terminal and full person.
"""
import argparse, hashlib, json, sys, unittest
from pathlib import Path
from dataclasses import asdict, replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs, carrier_person_backend as backend
from scripts import rotor_unload_adapter as control, person_event_continuation as hybrid
from scripts import rotating_locked_core as core, transfer_observation_guard as guard
from scripts import artifact_json, ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('design','input','audit','origin','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--observations',choices=('exact','missing'),default='exact')
    p.add_argument('--guard-steps',type=int,default=12);a=p.parse_args()
    if not 12<=a.guard_steps<=100:p.error('Guard window must be 12 to 100 one-millisecond steps')
    if a.output.exists():p.error('Fresh output required')
    parent_summary=json.loads((a.input/'summary.json').read_text()); audited=json.loads(a.audit.read_text());origin=json.loads(a.origin.read_text());cells=origin['cells']
    if parent_summary.get('probe_passed') is not True or audited.get('passed') is not True:p.error('Passing unload and independent audit required')
    for f in a.input.glob('*.json'):
        if audited['sources'].get(str(f.resolve()))!=hashlib.sha256(f.read_bytes()).hexdigest():p.error('Audit must refer to this exact parent')
    model,_=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    if json.loads(artifact_json.dumps(asdict(model)))!=origin['model']:p.error('Original complete physical model required')
    evaluate=inputs.receiver.evaluator(backend.evaluator());energy=evaluate(model,np.array(origin['initial']))[1]['accounted'];n=model.base.drive_size;b=model.base.person.size
    modules=(inputs,inputs.person_inputs,inputs.receiver,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,control,control.reference,hybrid,hybrid.interval,hybrid.interval.phase,hybrid.interval.geometry,hybrid.interval.jacobian,hybrid.interval.quadrature,hybrid.sync,core,guard)
    files=[Path(__file__),a.design,a.origin,a.audit,*a.input.glob('*.json'),Path('scripts/test_transfer_observation_guard.py'),*[Path(m.__file__) for m in modules]]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    a.output.mkdir(parents=True);(a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),observations=a.observations,guard_s=.001*a.guard_steps,sample_s=.001,hold_s=.02,body_threshold_m_s=.001,brake_capacity_Nm=150.,scope='Same physical state through sampled guard; ideal switch only if eligible. No finite contact dynamics, sensor model or human safety qualification.')))
    cases=[];state=None;rows=[]
    try:
        for tol in (1e-7,1e-8):
            parent=json.loads((a.input/f'{tol}.json').read_text());last=parent['steps'][-1]
            if last['modes']!=[0,0]:raise ValueError('Both ports locked required')
            events=tuple({**e,**{k:tuple(e[k]) for k in ('ports','before','after','capacities')}} for e in parent['events'])
            state=hybrid.State(tuple(last['physical']),time=last['time'],modes=(0,0),numerical_defect=last['numerical_defect'],projection_work=last['projection_work'],events=events)
            hybrid.validate_state(state)
            initial_state=state; origin_time=parent['steps'][0]['time']-.005;values=control.observation(model.base,np.array(parent['initial'])[:-1]);delta0=float(values[3]);current0=float(values[0])
            gs=guard.State(time=state.time);rows=[];maximum=np.zeros(2);peak=[0.]
            def command(t,z):return control.command(model.base,np.asarray(z)[:-1],initial_delta=delta0,initial_current=current0,elapsed=max(0.,t-origin_time))[0]
            def observed(m,z,*args,**kwargs):
                dy,r=evaluate(m,z,*args,**kwargs);peak[0]=max(peak[0],abs(r['current']));return dy,r
            def advance(isolated=False):
                global state,maximum
                clock=state.time
                y,report=core.advance(model,state.physical,.001,mechanical=model.base.drive.mechanical,evaluate=observed,heat_indices=np.r_[np.arange(n-9,n),model.base.size-1,model.size-1],clutch=not isolated,brake=True,caps=(0. if isolated else 150.,150.),connected=not isolated,isolated=isolated,duty_policy=(lambda t,z:0.) if isolated else (lambda t,z:command(clock+t,z)),maximum_step=.0005,tolerance=tol,method='Radau')
                maximum=np.maximum(maximum,report['maximum_load']);state=replace(state,physical=tuple(y),time=clock+.001,numerical_defect=state.numerical_defect+report['numerical_defect'])
            def record(label,decision=None):
                z=np.array(state.physical);r=evaluate(model,z,connected=label!='isolated_hold',isolated=label=='isolated_hold')[1]
                row=dict(time=state.time,phase=label,physical=state.physical,modes=state.modes,decision=decision,person_speed=float(np.linalg.norm(z[n+b:n+b+3])),equipment_speed=float(np.linalg.norm(z[9:12])),numerical_defect=state.numerical_defect,projection_work=state.projection_work,energy_error=float(r['accounted']+state.numerical_defect-state.projection_work-energy));rows.append(row);return row
            for index in range(a.guard_steps+1):
                if index:advance()
                z=np.array(state.physical);r=evaluate(model,z)[1];values=control.observation(model.base,z[:-1]);quiet=bool(max(np.linalg.norm(z[9:12]),np.linalg.norm(z[n+b:n+b+3]))<.001)
                observation=None if a.observations=='missing' else guard.Observation(state.time,float(values[0]),float(values[1]),float(r['mesh_torque']),0.,0.,0.)
                gs,decision=guard.update(guard.Parameters(),gs,time=state.time,observation=observation,brake_confirmed=state.modes[1]==0 and quiet)
                row=record('guard',decision);row['translation_quiet']=quiet;row['mechanical_brake_locked']=state.modes[1]==0
            released=decision['allow_disconnect']
            if released:
                before=state.physical;state=hybrid.command_boundary(model,state,mechanical=model.base.drive.mechanical,base=evaluate,duty=0.,caps=(0.,150.),connected=False,isolated=True)
                if state.physical!=before or state.modes!=(2,0):raise ValueError('Ideal switch must preserve state and open only clutch')
                record('switch')
                for index in range(20):advance(True);record('isolated_hold')
            case=dict(cells=cells,tolerance=tol,initial=asdict(initial_state),guard_state=asdict(gs),released=released,samples=rows,final=asdict(state),maximum_load_Nm=maximum.tolist(),maximum_current_A=peak[0]);cases.append(case)
            (a.output/f'{tol}.json').write_text(artifact_json.dumps(case));print(dict(tolerance=tol,released=released,decision=decision,final_person_speed=rows[-1]['person_speed']),flush=True)
        same_decision=cases[0]['released']==cases[1]['released'];same_samples=len(cases[0]['samples'])==len(cases[1]['samples'])
        temporal=max(float(np.max(abs(np.array(x['physical'])-z['physical']))) for x,z in zip(cases[0]['samples'],cases[1]['samples'])) if same_samples else None
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_transfer_observation_guard'))
        checks=dict(energy=all(abs(r['energy_error'])<1e-6 for c in cases for r in c['samples']),capacity=all(max(c['maximum_load_Nm'])<150 for c in cases),current=all(c['maximum_current_A']<100 for c in cases),decision_agreement=same_decision,temporal=same_samples and temporal<1e-4,missing_refused=a.observations!='missing' or not any(c['released'] for c in cases),tests=tests.wasSuccessful() and not tests.skipped,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(probe_passed=all(checks.values()),checks=checks,disconnected=all(c['released'] for c in cases),temporal_full_state=temporal,tests_run=tests.testsRun,qualified=False,scope='A passing refusal validates only this guard outcome, not isolated holding. Successful isolation would establish only the simulated 20 ms continuation, not indefinite support.')
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(report);raise SystemExit(0 if report['probe_passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(cases),last_state=None if state is None else asdict(state),completed_steps=rows)));raise
