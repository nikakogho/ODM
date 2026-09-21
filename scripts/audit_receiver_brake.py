"""Recompute final physical energy and reactions for the residual-motion brake probe."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_tracking_policy as control
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import explicit_friction_phase as phase,receiver_brake_trace as audit
from scripts.brake_capacity_profile import Profile

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--settling',type=Path,required=True);p.add_argument('--origin',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    parent=json.loads(a.settling.read_text());origin=json.loads(a.origin.read_text());summary=json.loads((a.input/'summary.json').read_text());manifest=json.loads((a.input/'manifest.json').read_text());cells=parent['cells']
    profile=Profile(**manifest.get('profile',{}));timing=dict(start=manifest.get('start_s',1.5),step=manifest.get('step_s',.005),duration=manifest['duration_s'],profile=profile)
    if 'profile' not in manifest and manifest['duration_s']!=.05:raise ValueError('Legacy trace supports only its original 50ms profile')
    model,_=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    _,initial,_,info=fixture.initial(cells);initial=np.r_[initial,0.]
    if not np.array_equal(initial,origin['initial']):raise ValueError('Original energy reference required')
    policy=control.build(model,initial,info['required_output_torque_Nm']);evaluate=inputs.receiver.evaluator(backend.evaluator());energy=evaluate(model,initial)[1]['accounted'];n=model.base.drive_size
    test_names=('test_receiver_lock_route','test_receiver_brake_trace','test_brake_capacity_profile','test_zero_capacity_brake_activation')
    a.output.mkdir(parents=True);files=[Path(__file__),Path(audit.__file__),Path('scripts/brake_capacity_profile.py'),Path('scripts/zero_capacity_brake_activation.py'),a.design,a.settling,a.origin,*a.input.glob('*.json'),*[Path(f) for f in manifest['sources']],*[Path('scripts/'+s+'.py') for s in test_names]]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};rows=[]
    for tol in (1e-7,1e-8):
        case=json.loads((a.input/f'{tol}.json').read_text());result=audit.inspect(case,parent['samples'][-1]['physical'],cells,**timing);y=np.array(case['samples'][-1]['physical'])
        duty=control.command(policy,model,case['samples'][-1]['time'],y)['duty']
        _,actual=phase.evaluate(model,y,duty,(150.,150.),mechanical=model.base.drive.mechanical,base=evaluate,friction_heat_indices=(n-2,n-1),modes=(0,0))
        result.update(tolerance=tol,original_energy_error_J=float(actual['accounted']+case['numerical_defect']-case['projection_work']-energy),clutch_reaction_Nm=float(actual['port_forces'][0]),brake_reaction_Nm=float(actual['port_forces'][1]))
        if 'profile' in manifest:
            errors=[]
            for index,row in enumerate(case['samples']):
                z=np.array(row['physical']);caps=profile.at(timing['step']*(index+1))
                _,physical=phase.evaluate(model,z,control.command(policy,model,row['time'],z)['duty'],caps,mechanical=model.base.drive.mechanical,base=evaluate,friction_heat_indices=(n-2,n-1),modes=tuple(row['modes']))
                error=float(physical['accounted']+row['numerical_defect']-row['projection_work']-energy)
                if not np.isfinite(error) or abs(error-row['original_energy_error'])>1e-10:raise ValueError('Every saved original-energy value must reproduce')
                errors.append(abs(error))
            result['maximum_recomputed_trace_energy_error_J']=max(errors)
        rows.append(result)
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.'+s for s in test_names]))
    checks=dict(parent_probe_passed=summary['probe_passed'] is True,reel_locked=all(r['reel_locked'] for r in rows),original_energy=max(abs(r['original_energy_error_J']) for r in rows)<1e-6,finite_capacity=max(abs(r[k]) for r in rows for k in ('clutch_reaction_Nm','brake_reaction_Nm'))<150.,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    if 'profile' in manifest:checks['all_saved_energy']=max(r['maximum_recomputed_trace_energy_error_J'] for r in rows)<1e-6
    result=dict(passed=all(checks.values()),checks=checks,cases=rows,sources=sources,tests_run=tests.testsRun,qualified=False,scope='Independent saved-state structural checks and direct endpoint recomputation, not an independent physical model or complete spatial refinement.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result)
