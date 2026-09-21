"""Recompute guard decisions and energy on retained finite-receiver states."""
import argparse, hashlib, json, sys, unittest
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import finite_handover_trace as audit,receiver_design_inputs as inputs
from scripts import carrier_person_backend as backend,transfer_observation_guard as guard
from scripts import rotor_unload_adapter as control,person_event_continuation as hybrid
from scripts import artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('input','parent','design','origin','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    manifest=json.loads((a.input/'manifest.json').read_text());summary=json.loads((a.input/'summary.json').read_text());origin=json.loads(a.origin.read_text());cells=origin['cells'];steps=round(manifest['guard_s']/.001)
    model,_=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    if json.loads(artifact_json.dumps(asdict(model)))!=origin['model']:raise ValueError('Original model required')
    modules=(audit,inputs,inputs.person_inputs,inputs.receiver,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,guard,control,control.reference,hybrid)
    files=[Path(__file__),Path('scripts/test_finite_handover_trace.py'),a.design,a.origin,*a.input.glob('*.json'),*a.parent.glob('*.json'),*[Path(m.__file__) for m in modules]]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    a.output.mkdir(parents=True);evaluate=inputs.receiver.evaluator(backend.evaluator());energy=evaluate(model,np.array(origin['initial']))[1]['accounted'];results=[]
    for tol in (1e-7,1e-8):
        c=json.loads((a.input/f'{tol}.json').read_text());parent=json.loads((a.parent/f'{tol}.json').read_text());r=audit.inspect(c,parent,steps);gs=guard.State(time=c['initial']['time']);maximum_error=0.
        for row in c['samples']:
            y=np.array(row['physical']);isolated=row['phase']!='guard';physical=evaluate(model,y,connected=not isolated,isolated=isolated)[1]
            error=physical['accounted']+row['numerical_defect']-row['projection_work']-energy
            if abs(error-row['energy_error'])>1e-10:raise ValueError('Energy metadata differs from recomputed original-reference inventory')
            maximum_error=max(maximum_error,abs(error))
            if row['phase']=='guard':
                v=control.observation(model.base,y[:-1]);obs=None if manifest['observations']=='missing' else guard.Observation(row['time'],float(v[0]),float(v[1]),float(physical['mesh_torque']),0.,0.,0.)
                gs,decision=guard.update(guard.Parameters(),gs,time=row['time'],observation=obs,brake_confirmed=row['mechanical_brake_locked'] and row['translation_quiet'])
                if decision!=row['decision']:raise ValueError('Guard decision differs from physical-state replay')
        if 'guard_state' in c and asdict(gs)!=c['guard_state']:raise ValueError('Retained supervisor state mismatch')
        f=c['final'];events=tuple({**e,**{k:tuple(e[k]) for k in ('ports','before','after','capacities')}} for e in f['events'])
        hybrid.validate_state(hybrid.State(tuple(f['physical']),f['time'],tuple(f['modes']),f['numerical_defect'],f['projection_work'],events))
        if c['released']:
            if f['events'][:-1]!=parent['events'] or f['events'][-1]['kind']!='command' or f['events'][-1]['capacities']!=[0.,150.] or f['events'][-1]['time']!=c['samples'][steps]['time']:raise ValueError('Exact switch history required')
        elif f['events']!=parent['events']:raise ValueError('Refusal must not create a switch event')
        results.append(dict(tolerance=tol,**r,maximum_original_energy_error_J=maximum_error,final_guard=asdict(gs)))
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_finite_handover_trace'))
    checks=dict(parent_probe=summary.get('probe_passed') is True,energy=all(r['maximum_original_energy_error_J']<1e-6 for r in results),tests=tests.wasSuccessful() and not tests.skipped,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,cases=results,tests_run=tests.testsRun,sources=sources,scope='Physical-state guard replay, exact switch boundaries and original-reference energy. Same physical equations; no independent model, measured sensors, spatial qualification or indefinite support.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(dict(passed=report['passed'],checks=checks,cases=results));raise SystemExit(0 if report['passed'] else 1)
