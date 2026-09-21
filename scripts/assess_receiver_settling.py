import argparse,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import settling_trace_audit as audit

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);file=a.input/'summary.json';parent=json.loads(file.read_text())
    files=[file,Path(__file__),Path(audit.__file__),Path('scripts/test_settling_trace_audit.py')];sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_settling_trace_audit'))
    result=audit.inspect(parent);checks=dict(parent_probe_passed=parent['probe_passed'] is True,physical_tail_quiet=result['sampled_tail_quiet'],tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result.update(passed=all(checks.values()),checks=checks,sources=sources,tests_run=tests.testsRun,qualified=False)
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result)
