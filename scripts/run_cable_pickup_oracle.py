"""Prospective front/entropy/weak-norm screen; prior L-infinity gate stays failed."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import cable_pickup_oracle as o

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(o.__file__),Path(o.flux.__file__),Path(o.flux.material_flux.__file__),Path('scripts/implicit_flux_trial.py'),Path('scripts/test_cable_pickup_oracle.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    limits=dict(gradient_mean_error=.001,velocity_mean_error=.02,front_error=.005,entropy_error=.001)
    (a.output/'manifest.json').write_text(json.dumps(dict(sources=sources,limits=limits),indent=2));rows=[]
    try:
        for n in (64,128,256,512):
            r=o.case(n);rows.append(r);(a.output/f'{n}.json').write_text(json.dumps(r,indent=2));print(r,flush=True)
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_cable_pickup_oracle'))
        checks={k:rows[-1][k]<v for k,v in limits.items()}
        checks.update(mean_refinement=all(b[k]<a[k] for a,b in zip(rows,rows[1:]) for k in ('gradient_mean_error','velocity_mean_error')),positive_loss=all(r['energy_loss']>0 for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,rows=rows,tests_run=tests.testsRun,scope='Exact 1D entropy-admissible axial pickup shock. Separate weak/front/entropy check, not retrospective passage of the prior pointwise-monotonicity gate or a full 3D pickup claim.')
        (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_rows=len(rows)),indent=2));raise
