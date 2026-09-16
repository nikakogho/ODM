"""Fresh rotating storage plus ALE cable: signed-flow conservation/refinement."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import carrier_cable_join as c,compiled_continuation as cp,artifact_json

def case(n,sign,scale,method):
    m=c.Model(c.carrier.Model(ea=100.,density=.2,dry_mass=40.,dry_inertia=(2.,2.,2.),outlet=(.1,.15,.03),drum_center=(.03,-.04,.01)),cells=n,flux='directional')
    initial=c.initial(m,speed=sign*.2,gradient=(1.02,.02,.01));before=c.evaluate(m,initial)[1];began=time.perf_counter();calls=0;minimum=0.
    def rhs(t,y):
        nonlocal calls,minimum
        calls+=1
        if calls>150000 or time.perf_counter()-began>300:raise RuntimeError('Declared rotating cable case budget')
        dy,row=c.evaluate(m,y[:-1]);minimum=min(minimum,row['kinetic_flux_defect']);return np.r_[dy,row['numerical_energy_defect_rate']]
    max_step=scale*.1/(n*np.sqrt(m.carrier.ea/m.carrier.density));solution=solve_ivp(rhs,(0.,.05),np.r_[initial,0.],method=method,rtol=1e-9,atol=1e-11,max_step=max_step)
    if not solution.success:raise RuntimeError(solution.message)
    end=solution.y[:-1,-1];after=c.evaluate(m,end)[1]
    return dict(cells=n,sign=sign,scale=scale,method=method,final=end.tolist(),energy_error=float(after['energy']+solution.y[-1,-1]-before['energy']),momentum_error=float(np.max(abs(after['momentum']-before['momentum']))),angular_error=float(np.max(abs(after['angular_momentum']-before['angular_momentum']))),closure_error=float(np.max(abs(after['closure']))),minimum_kinetic_defect=float(minimum),numerical_defect=float(solution.y[-1,-1]),paid_length=float(end[6]),payout_speed=float(end[15]),rotation=end[3:6].tolist(),calls=calls,elapsed_s=time.perf_counter()-began)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    args.output.mkdir(parents=True);files=[Path(__file__),Path(c.__file__),Path(c.carrier.__file__),Path(c.carrier.reference.__file__),Path(c.directional.__file__),Path(c.directional.sparse.__file__),Path(c.directional.flux.__file__),Path('scripts/implicit_flux_trial.py'),Path('scripts/test_carrier_cable_join.py'),Path('scripts/test_carrier_material_port.py')]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (args.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),prospective_limits=dict(energy=1e-8,momentum=1e-9,angular_finest=1e-5,closure=1e-9,endpoint=1e-3,time=1e-6))))
    rows=[]
    try:
        for sign in (-1,1):
            for n,scale,method in [(16,1.,'DOP853'),(32,1.,'DOP853'),(64,1.,'DOP853'),(64,.5,'DOP853'),(64,.5,'RK45')]:
                row=case(n,sign,scale,method);rows.append(row);(args.output/f'{sign}-{n}-{scale}-{method}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k!='final'},flush=True)
        temporal=max(float(np.max(abs(np.asarray(rows[start+2]['final'])-r['final']))) for start in (0,5) for r in rows[start+3:start+5]);spatial=max(float(np.max(abs(np.asarray(rows[start+1]['final'][:24])-rows[start+2]['final'][:24]))) for start in (0,5))
        with (args.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_carrier_material_port','scripts.test_carrier_cable_join']))
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<1e-8,momentum=max(r['momentum_error'] for r in rows)<1e-9,angular_finest=max(r['angular_error'] for r in rows if r['cells']==64)<1e-5,closure=max(r['closure_error'] for r in rows)<1e-9,endpoint=spatial<1e-3,time=temporal<1e-6,passive=min(r['minimum_kinetic_defect'] for r in rows)>-1e-8,inventory=all((r['paid_length']-1)*r['sign']>0 for r in rows),rotates=all(np.linalg.norm(r['rotation'])>1e-6 for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,endpoint_spatial=spatial,temporal=temporal,tests_run=tests.testsRun,scope='50 ms zero-gravity EA100 rotating carrier/annular storage/spatial ALE cable, payout and retrieval. No current, clutch/brake, harness, finite guide or hardware qualification.')
        (args.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (args.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
