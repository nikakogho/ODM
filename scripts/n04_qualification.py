"""Bounded runtime choice, temporal and independent-formula checks for N04."""
import argparse,json,time,unittest
from pathlib import Path
import numpy as np
from scripts import n04_model as a,n04_runtime as runtime


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);clock=time.perf_counter();results={}
    cases=[('nominal',.002,1e-5,'compiled',1,10000.),('half_step',.002,5e-6,'compiled',1,10000.),
        ('oracle',.0002,1e-5,'reference',1,10000.),('oracle_pair',.0002,1e-5,'compiled',1,10000.),
        ('stiff_four_cells',.001,5e-6,'compiled',4,2.5e6)]
    for name,duration,dt,backend,cells,ea in cases:
        c=a.reference();c['cable'].update(cells=cells,ea_N=ea)
        results[name]=runtime.run(output/name,c,duration=duration,dt=dt,backend=backend)
    def compare(x,y):
        result={k:float(np.max(abs(np.array(results[x]['final_state']['drive'][k])-results[y]['final_state']['drive'][k]))) for k in ('q','v','circuit')}
        result['pass']=all(v<1e-7 for v in result.values());return result
    comparisons=dict(time=compare('nominal','half_step'),independent=compare('oracle','oracle_pair'))
    with (output/'tests.log').open('w',encoding='utf-8') as log:
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames([
            'scripts.test_n04_model','scripts.test_n03_package','scripts.test_n02_feasibility','scripts.test_n_programme']))
    summary=dict(passed=tests.wasSuccessful() and all(r['completed'] and r['energy_pass'] and r['sources_unchanged'] and r['restart_roundtrip'] for r in results.values()) and all(r['pass'] for r in comparisons.values()),
        comparisons=comparisons,tests=tests.testsRun,tests_pass=tests.wasSuccessful(),elapsed_s=time.perf_counter()-clock,
        runtime_selection='Existing compiled variational common-state runtime, reference formulas retained as independent evaluation path',
        runtime_warning='Reported wall time per simulated second excludes compilation but includes diagnostics/restart; extrapolation is not a full mission benchmark.',
        hardware_or_mission_ready=False)
    (output/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(summary,flush=True);return summary


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.output)['passed'] else 1)
