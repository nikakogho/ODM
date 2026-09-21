"""Export a saved receiver case as explicit fresh-design inputs, not a restart."""
import argparse,hashlib,json,sys,unittest
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    data=json.loads(a.input.read_text());raw=data['model'];a.output.mkdir(parents=True)
    source='Assumed simulation case '+str(a.input.resolve())
    nested=dict(schema='rotating-person-model-v1',name='Receiver probe person and drive',units='SI-radians',model=raw['base'],provenance={k:dict(status='assumed',source=source) for k in inputs.person_inputs.SECTIONS})
    base,_=inputs.person_inputs.parse(artifact_json.dumps(nested).encode());model=inputs.receiver.Model(base,**{k:tuple(raw[k]) for k in inputs.FIELDS})
    doc=inputs.document(model,nested,'Finite receiver probe design',{k:dict(status='assumed',source=source) for k in inputs.FIELDS})
    files=[Path(__file__),Path(inputs.__file__),Path(inputs.receiver.__file__),Path(inputs.person_inputs.__file__),Path('scripts/test_receiver_design_inputs.py'),a.input]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    target=a.output/'design.json';target.write_text(artifact_json.dumps(doc));restored,_=inputs.parse(target.read_bytes())
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_receiver_design_inputs'))
    checks=dict(exact_model=json.loads(artifact_json.dumps(asdict(restored)))==raw,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,sources=sources,tests_run=tests.testsRun,scope='Editable geometry/compliance and nested person/drive design. Creates a fresh scenario; no persistent state, restart, calibration, strength or hardware qualification.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result));print(dict(passed=result['passed'],checks=checks));raise SystemExit(0 if result['passed'] else 1)
