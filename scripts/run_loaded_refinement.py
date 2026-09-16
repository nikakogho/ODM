"""Finer mesh and effective temporal refinement; old mixed-unit fail retained."""
import argparse,hashlib,json,os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import run_rotating_loaded_travel as travel,loaded_error_metrics as metrics


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():p.error('Fresh output required')
    args.output.mkdir(parents=True)
    old=Path('work/r13-rotating-loaded-travel-v1');source_manifest=json.loads((old/'manifest.json').read_text())
    # The travel runner now exposes tolerance as an explicit argument; all
    # model and integrator sources of the baseline must still be unchanged.
    for path,digest in source_manifest['sources'].items():
        if Path(path).resolve()!=Path(travel.__file__).resolve() and hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
            raise ValueError(f'Baseline numerical source changed: {path}')
    baseline=[json.loads((old/f'powered-{n}-0.001.json').read_text()) for n in (8,16)]
    files=[Path(__file__),Path(travel.__file__),Path(metrics.__file__),Path('scripts/test_loaded_error_metrics.py')]
    sources={**source_manifest['sources'],**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    original_metrics=metrics.compare(*baseline)
    (args.output/'manifest.json').write_text(travel.artifact_json.dumps(dict(sources=sources,runtime=travel.checkpoint.runtime(),numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},limits=metrics.LIMITS,
        baseline_hashes={str(old/f'powered-{n}-0.001.json'):hashlib.sha256((old/f'powered-{n}-0.001.json').read_bytes()).hexdigest() for n in (8,16)},
        original_metrics=original_metrics,scope='32-cell refinement and tenfold tighter 16-cell tolerance; diagnostic SI budgets do not retroactively pass the original mixed-coordinate gate.')))
    rows=[]
    try:
        fast,_=travel.window.compiled.adapters();m,y,duty,_=travel.window.fixture.initial(8);fast.evaluate(m,y,duty)
        for n,tolerance in ((32,1e-9),(16,1e-10)):
            row=travel.case(n,'powered',.001,fast,tolerance=tolerance);rows.append(row)
            (args.output/f'powered-{n}-{tolerance}.json').write_text(travel.artifact_json.dumps(row))
        fine=metrics.compare(baseline[1],rows[0]);temporal=metrics.compare(baseline[1],rows[1])
        # Require the mesh-dominating motor rate to improve, not merely fit a
        # changed numerical budget. Other channels retain explicit SI bounds.
        old_steps=sum(r['report']['accepted_steps'] for r in baseline[1]['rows'])
        new_steps=sum(r['report']['accepted_steps'] for r in rows[1]['rows'])
        with (args.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_loaded_error_metrics'))
        checks=dict(spatial_units=all(fine[k]<v for k,v in metrics.LIMITS.items()),
            temporal_units=all(temporal[k]<v*.1 for k,v in metrics.LIMITS.items()),
            mesh_improves=fine['motor_rate_rad_s']<original_metrics['motor_rate_rad_s'],
            refinement_effective=new_steps>old_steps,energy=max(abs(r['energy_error']) for c in rows for r in c['rows'])<1e-6,
            current=max(c['maximum_rhs_current'] for c in rows)<100.,clutch=max(c['maximum_clutch'] for c in rows)<150.,tests=tests.wasSuccessful(),
            sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,coarse=original_metrics,fine=fine,temporal=temporal,steps=(old_steps,new_steps),tests_run=tests.testsRun)
        (args.output/'summary.json').write_text(travel.artifact_json.dumps(result));print(result,flush=True)
        raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (args.output/'failure.json').write_text(travel.artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
