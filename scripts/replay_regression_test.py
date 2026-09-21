"""One unchanged-source regression replay; never substitutes for a full suite."""
import argparse,hashlib,json,os,sys,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',type=Path,required=True);p.add_argument('--test',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    parent=json.loads(a.parent.read_text());sources=parent['source_manifest']
    if not all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()):p.error('Original full-suite source manifest must still match')
    a.output.mkdir(parents=True);start=time.perf_counter()
    with (a.output/'tests.log').open('w') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName(a.test))
    checks=dict(test_passed=result.wasSuccessful(),one_test=result.testsRun==1,no_skips=not result.skipped,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,tests_run=result.testsRun,elapsed_s=time.perf_counter()-start,parent=str(a.parent.resolve()),parent_sha256=hashlib.sha256(a.parent.read_bytes()).hexdigest(),sources=sources,test=a.test,numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},scope='Exact one-test unchanged-source replay. Caller must record resource isolation separately; not a full regression pass or a proof of why another run timed out.')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False));print({k:v for k,v in report.items() if k!='sources'});raise SystemExit(0 if report['passed'] else 1)
