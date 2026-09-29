"""Bounded driven derivative regression, method check and continuation probe."""
from pathlib import Path
import unittest,numpy as np
from scripts import artifact_json
from work.n09_route_development import retrieve_probe as probe


def main():
    out=Path('work/n09-driven-preload-v2')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir()
    with (out/'tests.log').open('w',encoding='utf-8') as log:
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_n09_driven_held_block','scripts.test_n04_model','scripts.test_n09_held_block']))
    if not tests.wasSuccessful() or tests.skipped:raise RuntimeError('Regression failed')
    results=[]
    for name,duration,method in [('old-short',.1,'held'),('local-short',.1,'held-driven-local'),('local-join',1.05,'held-driven-local')]:
        r=probe.run(duration,preload_derivative=method);(out/(name+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8');results.append(r)
        print(name,{k:r[k] for k in ('completed','accepted_end_s','failure','energy_passed','sources_unchanged','wall_s')},flush=True)
        if not r['completed'] or not r['sources_unchanged']:break
    compare=None
    if len(results)>=2 and all(r['completed'] for r in results[:2]):
        A,B=results[:2];compare=dict(position_m=float(np.max(abs(np.array(A['final_state']['drive']['q'])-B['final_state']['drive']['q']))),
            velocity_SI=float(np.max(abs(np.array(A['final_state']['drive']['v'])-B['final_state']['drive']['v']))),
            circuit_SI=float(np.max(abs(np.array(A['final_state']['drive']['circuit'])-B['final_state']['drive']['circuit']))))
    summary=dict(tests=tests.testsRun,short_method_differences=compare,cases=[{k:r[k] for k in ('completed','accepted_end_s','failure','energy_passed','sources_unchanged','wall_s')} for r in results],
        physical_route_qualified=False,mission_qualified=False)
    (out/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8');print(summary,flush=True)


if __name__=='__main__':main()
