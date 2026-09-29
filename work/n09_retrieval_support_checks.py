from pathlib import Path
import hashlib,json,time,unittest
from scripts import n09_routed_checkpoint as checkpoint


def main():
    out=Path('work/n09-retrieval-support-checks-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();began=time.perf_counter()
    modules=['scripts.test_n09_routed_checkpoint','scripts.test_n09_retrieval_comparison','scripts.test_n09_finite_redirect',
        'scripts.test_n09_zero_slip_join','scripts.test_n09_routed_observer']
    paths=[Path(x.replace('.','/')+'.py') for x in modules]
    paths += [Path(__file__),Path('scripts/n09_retrieval_comparison.py'),Path('scripts/n09_finite_redirect.py')]
    def sources():return {**checkpoint.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    before=sources()
    with (out/'tests.log').open('w') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(modules))
    report=dict(tests=result.testsRun,passed=result.wasSuccessful(),skipped=len(result.skipped),sources=before,sources_unchanged=before==sources(),wall_s=time.perf_counter()-began)
    (out/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='sources'})
    if not result.wasSuccessful() or result.skipped:raise RuntimeError('Focused regression failed')


if __name__=='__main__':main()
