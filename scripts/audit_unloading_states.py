"""Recompute receiver unload forces/energy from saved states and original model."""
import argparse, hashlib, json, sys, unittest
from pathlib import Path
from dataclasses import asdict, replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import unloading_trace_audit as audit, receiver_design_inputs as inputs
from scripts import carrier_person_backend as backend, explicit_friction_phase as phase
from scripts import rotor_unload_adapter as control, artifact_json, ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('design','input','parent','origin','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    origin=json.loads(a.origin.read_text()); summary=json.loads((a.input/'summary.json').read_text())
    model,_=inputs.parse(a.design.read_bytes()); cells=origin['cells']
    model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    if json.loads(artifact_json.dumps(asdict(model)))!=origin['model']:raise ValueError('Original complete model required')
    modules=(audit,audit.history,inputs,inputs.person_inputs,inputs.receiver,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,phase,control,control.reference)
    files=[Path(__file__),Path('scripts/test_unloading_trace_audit.py'),a.design,a.origin,*a.input.glob('*.json'),*a.parent.glob('*.json'),*[Path(m.__file__) for m in modules]]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    a.output.mkdir(parents=True); evaluate=inputs.receiver.evaluator(backend.evaluator())
    energy=evaluate(model,np.array(origin['initial']))[1]['accounted']; n=model.base.drive_size; cases=[]
    for tol in (1e-7,1e-8):
        c=json.loads((a.input/f'{tol}.json').read_text()); parent=json.loads((a.parent/f'{tol}.json').read_text())
        result=audit.inspect(c,parent,cells); values=control.observation(model.base,np.array(c['initial'])[:-1]); t0=parent['samples'][-1]['time']; rows=[]
        for r in c['steps']:
            y=np.array(r['physical']); duty=control.command(model.base,y[:-1],initial_delta=float(values[3]),initial_current=float(values[0]),elapsed=r['time']-t0)[0]
            _, actual=phase.evaluate(model,y,duty,(150.,150.),mechanical=model.base.drive.mechanical,base=evaluate,friction_heat_indices=(n-2,n-1),modes=(0,0))
            quantities=dict(clutch_reaction_Nm=float(actual['port_forces'][0]),brake_reaction_Nm=float(actual['port_forces'][1]),mesh_torque_Nm=float(actual['mesh_torque']),energy_error=float(actual['accounted']+r['numerical_defect']-r['projection_work']-energy))
            if any(abs(quantities[k]-r[k])>1e-10 for k in quantities):raise ValueError('Saved reaction/energy metadata mismatch')
            rows.append(dict(time=r['time'],**quantities))
        cases.append(dict(tolerance=tol,**result,trace=rows))
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_unloading_trace_audit'))
    checks=dict(parent_probe=summary.get('probe_passed') is True,energy=all(abs(r['energy_error'])<1e-6 for c in cases for r in c['trace']),capacity=all(max(abs(r['clutch_reaction_Nm']),abs(r['brake_reaction_Nm']))<150 for c in cases for r in c['trace']),transferred=all(abs(c['trace'][-1]['brake_reaction_Nm'])>100 and abs(c['trace'][-1]['clutch_reaction_Nm'])<1 for c in cases),tests=tests.wasSuccessful() and not tests.skipped,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,cases=cases,tests_run=tests.testsRun,sources=sources,qualified=False,scope='Independent saved-state recomputation with the same physical equations. Not independent physical validation, spatial refinement, sensor validation or disconnection.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(dict(passed=report['passed'],checks=checks));raise SystemExit(0 if report['passed'] else 1)
