"""Pure reference-evaluation timing; not a whole-simulation speed claim."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import cached_tracking_reference as candidate


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(candidate.__file__),Path(candidate.original.__file__),Path('scripts/test_cached_tracking_reference.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    parameters=candidate.original.Parameters(120.,45.,40000.,200.);rows=[]
    for repeat in range(3):
        for name,fn in [('original',candidate.original.reference),('cached',candidate.reference)] if repeat%2==0 else [('cached',candidate.reference),('original',candidate.original.reference)]:
            start=time.perf_counter()
            for i in range(2000):fn(parameters,(i%700)/1000.)
            rows.append(dict(repeat=repeat,implementation=name,seconds=time.perf_counter()-start,calls=2000))
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_cached_tracking_reference'))
    result=dict(passed=tests.wasSuccessful() and all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),tests_run=tests.testsRun,rows=rows,sources=sources,
        scope='Exact arithmetic reference candidate; no plant force or integrator change, no whole-trajectory timing claim and not yet adopted.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
