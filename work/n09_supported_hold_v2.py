"""Repeated/refined actual assembly hold; RuntimeWarnings are failures."""
from pathlib import Path
import time,unittest,warnings
from scripts import artifact_json
from work.n09_route_development import supported_hold as hold


def main():
    out=Path('work/n09-routed-supported-hold-v2')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();began=time.perf_counter();results=[]
    with (out/'regression.txt').open('w',encoding='utf-8') as log:
        suite=unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_n09_initialized_bdf','scripts.test_n09_held_block','scripts.test_n09_routed_initial'])
        tested=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    if not tested.wasSuccessful() or tested.skipped:raise RuntimeError('Regression failed or skipped')
    for cells,tol,step in ((16,1e-6,.001),(16,1e-7,.0005),(32,1e-6,.001)):
        with warnings.catch_warnings():
            warnings.simplefilter('error',RuntimeWarning)
            result=hold.run(.02,tol,cells,step)
        name=f'hold{cells}-{tol:g}.json';(out/name).write_text(artifact_json.dumps(result),encoding='utf-8')
        row={k:result[k] for k in ('completed','passed','failure','sources_unchanged','accepted_end_s','peaks','wall_s')};row['file']=name
        results.append(row);print(row,flush=True)
    (out/'summary.json').write_text(artifact_json.dumps(dict(cases=results,tests=tested.testsRun,passed=all(r['passed'] and r['sources_unchanged'] for r in results),wall_s=time.perf_counter()-began)),encoding='utf-8')


if __name__=='__main__':main()
