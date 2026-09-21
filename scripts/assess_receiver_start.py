import argparse,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_start_quality as quality


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    inputs=[a.input/'summary.json',*[a.input/f'{n}-{tol}.json' for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8))]]
    parent,*cases=[json.loads(f.read_text()) for f in inputs];a.output.mkdir(parents=True)
    files=[Path(__file__),Path(quality.__file__),Path('scripts/test_receiver_start_quality.py'),*inputs]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};results=[quality.inspect(c) for c in cases]
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_receiver_start_quality'))
    checks=dict(parent_passed=parent['passed'] is True,actual_motion=all(r['passed'] for r in results),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,cases=results,sources=sources,tests_run=tests.testsRun)
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result);raise SystemExit(0 if result['passed'] else 1)
