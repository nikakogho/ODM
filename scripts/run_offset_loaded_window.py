"""Full-stiffness 3D off-center outlet load: a component, not harness approval."""
import argparse,hashlib,os,sys,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import run_rotating_loaded_window as window,offset_supported_inventory as offset


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    sources={**window.checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in
        (Path(__file__),Path(offset.__file__),Path(window.__file__),Path(window.fixture.__file__),Path(window.compiled.__file__),Path(window.compiled.k.__file__),Path(window.compiled.interval.__file__),Path('scripts/test_offset_supported_inventory.py'))}}
    (a.output/'manifest.json').write_text(window.artifact_json.dumps(dict(sources=sources,runtime=window.checkpoint.runtime(),numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},duration=.01,
        limits=dict(energy=1e-6,closure=1e-9,spatial=1e-4,temporal=1e-5,clutch=150.),
        scope='Fresh 160kg full-stiffness off-center outlet (0.10,0.15,0.03)m; ideal fixed anchor, unbalanced initial body torque, no harness restraint invented.')))
    rows=[]
    try:
        fast,advance=window.compiled.adapters();m,y,duty,_=offset.initial();fast.evaluate(m,y,duty)
        run=window.compiled.k.injected(window.case,fixture=SimpleNamespace(initial=offset.initial,current=offset.base.current))
        for n,method,step in ((8,'Radau',.001),(16,'Radau',.001),(16,'Radau',.0005),(16,'RK45',.000002)):
            row=run(n,'hold',method,step,advance);rows.append(row)
            (a.output/f'{n}-{method}-{step}.json').write_text(window.artifact_json.dumps(row))
            print({k:v for k,v in row.items() if k not in ('initial','final','samples')},flush=True)
        spatial=float(max(abs(np.array(rows[0]['final'][:24])-rows[1]['final'][:24])))
        temporal=max(float(max(abs(np.array(rows[1]['final'])-r['final']))) for r in rows[2:])
        with (a.output/'tests.log').open('w') as log:
            tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_offset_supported_inventory','scripts.test_rotating_world_covariance','scripts.test_locked_solver_statistics']))
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<1e-6,closure=max(r['closure_error'] for r in rows)<1e-9,
            spatial=spatial<1e-4,temporal=temporal<1e-5,capacity=max(r['maximum_clutch'] for r in rows)<150.,
            three_dimensional=abs(rows[1]['rotation'][0])>1e-5 and abs(rows[1]['rotation'][2])>1e-5,
            tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial=spatial,temporal=temporal,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(window.artifact_json.dumps(result));print(result,flush=True)
        raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(window.artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
