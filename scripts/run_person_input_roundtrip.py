"""Export current full geometry/physics and verify parser changes real forces."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import person_drive_inputs as inputs,supported_carrier_person as fixture,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    m,y,duty,info=fixture.initial(8)
    doc=inputs.document(m,'provisional 120kg person plus 40kg carried reference',{k:dict(status='assumed',source='Explicit simulation fixture; physical dimensions and calibration not supplied') for k in inputs.SECTIONS})
    raw=inputs.old.common.canonical(doc).encode();(a.output/'model.json').write_bytes(raw);loaded,_=inputs.parse(raw)
    original,old=inputs.join.evaluate(m,y,duty,(150.,0.));restored,new=inputs.join.evaluate(loaded,y,duty,(150.,0.))
    variant=json.loads(raw);variant['model']['straps'][0]['chassis_point'][0]+=.1
    changed,_=inputs.parse(inputs.old.common.canonical(variant).encode());dy,other=inputs.join.evaluate(changed,y,duty,(150.,0.))
    (a.output/'offset-model.json').write_text(inputs.old.common.canonical(variant))
    # State is explicitly exported as a fresh initial condition, not a restart
    # certificate. Model edits never inherit the original energy reference.
    (a.output/'initial-condition.json').write_text(artifact_json.dumps(dict(time=0.,physical=y.tolist(),duty=duty,caps=[150.,0.],model_file='model.json',scope='Fresh reference only; not a resumable session')))
    modules=(inputs,inputs.old,inputs.old.common,inputs.drive_inputs,fixture,fixture.initial_drive,inputs.join,inputs.join.legacy,inputs.join.legacy.b)
    files=[Path(__file__),*[Path(x.__file__) for x in modules],Path('scripts/test_person_drive_inputs.py')]
    sources={**inputs.drive_inputs.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_person_drive_inputs'))
    force_change=float(np.max(abs(other['person_strap_force']-old['person_strap_force'])))
    checks=dict(model=loaded==m,derivative=np.array_equal(original,restored),energy=old['accounted']==new['accounted'],
        changed_geometry_changes_person_force=force_change>1.,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,tests_run=tests.testsRun,person_generalized_force_change=force_change,
        sources=sources,scope='Complete model export/parse and actual derivative parity; offset geometry changes physical force. Not arbitrary-input trajectory qualification or live-state reinterpretation.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result);raise SystemExit(0 if result['passed'] else 1)
