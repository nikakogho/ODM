from pathlib import Path
import hashlib,json,time,unittest


def main():
    out=Path('work/n09-direct-exit-equations-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();start=time.perf_counter()
    modules=['scripts.test_n09_helix_storage','scripts.test_n09_single_layer_storage','scripts.test_n09_phased_carriage','scripts.test_n09_direct_exit_route']
    paths=[Path(x.replace('.','/')+'.py') for x in modules]
    paths += [Path('scripts/'+x+'.py') for x in ('n09_helix_storage','n09_single_layer_storage','n09_phased_carriage','n09_direct_exit_route','n09_finite_redirect','n09_single_layer_route','n09_spool_route')]
    paths += [Path('experiments/variational_winding.py'),Path(__file__)]
    def sources():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    before=sources()
    with (out/'tests.log').open('w') as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(modules))
    result=dict(tests=r.testsRun,passed=r.wasSuccessful(),skipped=len(r.skipped),sources=before,sources_unchanged=before==sources(),wall_s=time.perf_counter()-start,
        integrated=False,scope='Exact geometric/mass/work helper checks, not a trajectory or N09 completion')
    (out/'summary.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k!='sources'})
    if not r.wasSuccessful() or r.skipped:raise RuntimeError('Equation regression failed')


if __name__=='__main__':main()
