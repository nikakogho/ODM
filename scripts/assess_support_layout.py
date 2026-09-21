import argparse,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import support_layout_audit as audit

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    file=a.input/'summary.json';case=json.loads(file.read_text());a.output.mkdir(parents=True)
    files=[file,Path(__file__),Path(audit.__file__),Path(audit.settling.__file__),*[Path('scripts/'+s+'.py') for s in ('test_support_layout_audit','test_settling_trace_audit','four_point_support','test_four_point_support')]]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_support_layout_audit','scripts.test_settling_trace_audit','scripts.test_four_point_support']))
    result=audit.inspect(case);checks=dict(physical_observations=result['passed'],tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result.update(passed=all(checks.values()),checks=checks,sources=sources,tests_run=tests.testsRun,qualified=False)
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result)
