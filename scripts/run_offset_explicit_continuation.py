"""Independent explicit off-center continuation in bounded physical intervals."""
import argparse,hashlib,json,os,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import run_rotating_loaded_window as w,offset_supported_inventory as fixture
from scripts import loaded_error_metrics as metrics


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);old=Path('work/r13-offset-loaded-window-v2')
    manifest=json.loads((old/'manifest.json').read_text())
    for f,h in manifest['sources'].items():
        if hashlib.sha256(Path(f).read_bytes()).hexdigest()!=h:raise ValueError(f'Reference source changed: {f}')
    reference=json.loads((old/'16-Radau-0.001.json').read_text());coarse=json.loads((old/'8-Radau-0.001.json').read_text())
    sources={**manifest['sources'],str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),str(Path(metrics.__file__).resolve()):hashlib.sha256(Path(metrics.__file__).read_bytes()).hexdigest()}
    (a.output/'manifest.json').write_text(w.artifact_json.dumps(dict(sources=sources,numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},duration=.01,interval_duration=.0025,step=.000002,
        reference_sha256=hashlib.sha256((old/'16-Radau-0.001.json').read_bytes()).hexdigest(),limits=dict(energy=1e-6,temporal_full_state=1e-5),
        scope='Four contiguous 2.5ms intervals retain physical state and original energy. Same RK45 step/tolerance and 120s per-interval budget; comparison against prior two-interval Radau reference. Not a retry of the old two-interval runtime gate.')))
    rows=[]
    try:
        fast,advance=w.compiled.adapters();m,initial,duty,_=fixture.initial(16);fast.evaluate(m,initial,duty)
        energy=fast.evaluate(m,initial,duty)[1]['accounted'];state=initial.copy();defect=0.;samples=[state.tolist()]
        for i in range(4):
            state,row=advance(m,state,.0025,clutch=True,caps=(150.,0.),duty=duty,maximum_step=.000002,method='RK45',tolerance=1e-9)
            rows.append(row);defect+=row['numerical_defect'];samples.append(state.tolist())
            (a.output/f'interval-{i+1}.json').write_text(w.artifact_json.dumps(dict(time=(i+1)*.0025,final=state.tolist(),report=row)))
            print(dict(time=(i+1)*.0025,report=row),flush=True)
        row=fast.evaluate(m,state,duty)[1];difference=float(max(abs(state-np.array(reference['final']))))
        spatial=metrics.compare(coarse,reference);temporal=metrics.compare(reference,dict(cells=16,samples=samples[::2]))
        error=float(row['accounted']+defect-energy)
        checks=dict(energy=abs(error)<1e-6,temporal=difference<1e-5,closure=float(max(abs(row['closure'])))<1e-9,
                    sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,energy_error=error,difference=difference,spatial=spatial,temporal=temporal,
                    dimensional_spatial_diagnostic=all(spatial[k]<v for k,v in metrics.LIMITS.items()),original_mixed_spatial_pass=spatial['legacy_mixed_max']<1e-4)
        (a.output/'summary.json').write_text(w.artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(w.artifact_json.dumps(dict(error=repr(exc),completed_intervals=len(rows))));raise
