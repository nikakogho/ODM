"""Independent full-person comparison of saved startup/stop campaign states."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import person_trace_quality as quality


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    inputs=[a.input/'summary.json',*[a.input/f'{n}-{tol}.json' for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8))]]
    source_summary,*cases=[json.loads(f.read_text()) for f in inputs]
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(quality.__file__),Path('scripts/test_person_trace_quality.py'),*inputs]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    spatial=quality.compare(cases[0],cases[1]);temporal=quality.compare(cases[1],cases[2]);motion=quality.motion(cases[1])
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_person_trace_quality'))
    checks=dict(source_campaign_passed=source_summary['passed'] is True,spatial=spatial['passed'],temporal=temporal['passed'],tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,spatial=spatial,temporal=temporal,motion=motion,tests_run=tests.testsRun,sources=sources,
        scope='All saved root position/rates and segment rotation-coordinate/rates, not just vertical rise. No anatomical tolerance or hardware safety acceptance.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result)
    raise SystemExit(0 if result['passed'] else 1)
