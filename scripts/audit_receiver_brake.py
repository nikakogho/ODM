"""Recompute final physical energy and reactions for the residual-motion brake probe."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_tracking_policy as control
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import explicit_friction_phase as phase,receiver_brake_trace as audit

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--settling',type=Path,required=True);p.add_argument('--origin',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    parent=json.loads(a.settling.read_text());origin=json.loads(a.origin.read_text());summary=json.loads((a.input/'summary.json').read_text());cells=parent['cells']
    model,_=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    _,initial,_,info=fixture.initial(cells);initial=np.r_[initial,0.]
    if not np.array_equal(initial,origin['initial']):raise ValueError('Original energy reference required')
    policy=control.build(model,initial,info['required_output_torque_Nm']);evaluate=inputs.receiver.evaluator(backend.evaluator());energy=evaluate(model,initial)[1]['accounted'];n=model.base.drive_size
    a.output.mkdir(parents=True);files=[Path(__file__),Path(audit.__file__),a.design,a.settling,a.origin,*a.input.glob('*.json'),*[Path('scripts/'+s+'.py') for s in ('test_receiver_lock_route','test_receiver_brake_trace')]]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};rows=[]
    for tol in (1e-7,1e-8):
        case=json.loads((a.input/f'{tol}.json').read_text());result=audit.inspect(case,parent['samples'][-1]['physical'],cells);y=np.array(case['samples'][-1]['physical'])
        duty=control.command(policy,model,case['samples'][-1]['time'],y)['duty']
        _,actual=phase.evaluate(model,y,duty,(150.,150.),mechanical=model.base.drive.mechanical,base=evaluate,friction_heat_indices=(n-2,n-1),modes=(0,0))
        result.update(tolerance=tol,original_energy_error_J=float(actual['accounted']+case['numerical_defect']-case['projection_work']-energy),clutch_reaction_Nm=float(actual['port_forces'][0]),brake_reaction_Nm=float(actual['port_forces'][1]));rows.append(result)
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_receiver_lock_route','scripts.test_receiver_brake_trace']))
    checks=dict(parent_probe_passed=summary['probe_passed'] is True,reel_locked=all(r['reel_locked'] for r in rows),original_energy=max(abs(r['original_energy_error_J']) for r in rows)<1e-6,finite_capacity=max(abs(r[k]) for r in rows for k in ('clutch_reaction_Nm','brake_reaction_Nm'))<150.,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,cases=rows,sources=sources,tests_run=tests.testsRun,qualified=False,scope='Independent saved-state structural checks and direct endpoint recomputation, not an independent physical model or complete spatial refinement.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result)
