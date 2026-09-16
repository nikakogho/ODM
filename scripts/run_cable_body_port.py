"""Evolving off-center cable/body port: space/time and independent solver checks."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
from dataclasses import replace
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import cable_body_port as p,artifact_json

def case(n,scale,method):
    m=p.Model(p.body.Model((p.body.Segment(-1,40.,(2.,2.,2.)),),gravity=(0.,0.,0.)),p.cable.Model(cells=n,masses=(1.,.45)),mount=(0.,.2,.1));initial=p.initial(m);before=p.evaluate(m,initial)[1];began=time.perf_counter();calls=0
    def rhs(t,y):
        nonlocal calls
        calls+=1
        if calls>100000 or time.perf_counter()-began>120:raise RuntimeError('Declared rotating port case budget')
        dy,r=p.evaluate(m,y[:-2]);return np.r_[dy,r['body_heat_rate'],r['numerical_dissipation_rate']]
    max_step=scale*.1*m.cable.length/(n*np.sqrt(m.cable.material.ea/m.cable.material.density));sol=solve_ivp(rhs,(0.,.05),np.r_[initial,0.,0.],rtol=1e-9,atol=1e-11,method=method,max_step=max_step)
    if not sol.success:raise RuntimeError(sol.message)
    end=sol.y[:-2,-1];after=p.evaluate(m,end)[1]
    return dict(cells=n,scale=scale,method=method,final=end.tolist(),energy_error=float(after['energy']+sum(sol.y[-2:,-1])-before['energy']),momentum_error=float(np.max(abs(after['momentum']-before['momentum']))),angular_error=float(np.max(abs(after['angular_momentum']-before['angular_momentum']))),closure_error=float(np.max(abs(after['closure']))),rotation=end[3:6].tolist(),physical_heat=float(sol.y[-2,-1]),numerical_defect=float(sol.y[-1,-1]),elapsed_s=time.perf_counter()-began,calls=calls)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    args.output.mkdir(parents=True)
    files=[Path(__file__),Path(p.__file__),Path(p.body.__file__),Path(p.cable.__file__),Path(p.cable.base.__file__),Path(p.cable.base.f.__file__),Path(p.cable.flux.__file__),Path('scripts/implicit_flux_trial.py'),Path('experiments/variational_winding.py'),Path('scripts/test_cable_body_port.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};(args.output/'manifest.json').write_text(json.dumps(dict(sources=sources,limits=dict(energy=1e-8,momentum=1e-9,angular_finest=1e-6,closure=1e-9,endpoint=1e-3,time=1e-6)),indent=2));rows=[]
    try:
        for n,scale,method in [(16,1.,'DOP853'),(32,1.,'DOP853'),(64,1.,'DOP853'),(64,.5,'DOP853'),(64,.5,'RK45')]:
            r=case(n,scale,method);rows.append(r);(args.output/f'{n}-{scale}-{method}.json').write_text(artifact_json.dumps(r));print({k:v for k,v in r.items() if k!='final'},flush=True)
        temporal=max(float(np.max(abs(np.array(rows[2]['final'])-r['final']))) for r in rows[3:]);spatial=float(np.max(abs(np.array(rows[1]['final'][:18])-rows[2]['final'][:18])))
        with (args.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_cable_body_port'))
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<1e-8,momentum=max(r['momentum_error'] for r in rows)<1e-9,angular_finest=max(r['angular_error'] for r in rows[2:])<1e-6,closure=max(r['closure_error'] for r in rows)<1e-9,endpoint=spatial<1e-3,time=temporal<1e-6,rotates=all(np.linalg.norm(r['rotation'])>1e-5 for r in rows),nonnegative_ledgers=all(min(r['physical_heat'],r['numerical_defect'])>=-1e-12 for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,endpoint_spatial=spatial,temporal=temporal,tests_run=tests.testsRun,scope='50 ms soft EA100 fixed-material cable and freely rotating 40 kg body; no winding/mass transfer, gravity, drive or human harness qualification')
        (args.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (args.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
