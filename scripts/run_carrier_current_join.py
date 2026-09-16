"""Prospective powered/isolated rotating electrical free-port trajectories."""
import argparse,hashlib,time,unittest,sys
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import carrier_current_join as c, artifact_json,compiled_continuation as cp
from scripts.test_carrier_current_join import fixture


def case(n,isolated,scale,method):
    from dataclasses import replace
    m=fixture();m=replace(m,mechanical=replace(m.mechanical,cells=n,flux='directional',carrier=replace(m.mechanical.carrier,dry_mass=40.,dry_inertia=(2.,2.,2.),outlet=(.1,.15,.03),drum_center=(.03,-.04,.01))))
    y=c.initial(m,speed=.1,gradient=(1.02,.02,.01));size=24+6*n;y[size]=2.;y[16]=5.
    switches=dict(connected=not isolated,isolated=isolated)
    before=c.evaluate(m,y,.05,**switches)[1];begin=time.perf_counter();calls=0;maximum=0.
    def rhs(t,z):
        nonlocal calls,maximum
        calls+=1
        if calls>150000 or time.perf_counter()-begin>300:raise RuntimeError('Declared current-join case budget')
        dy,row=c.evaluate(m,z[:-1],.05,**switches);maximum=max(maximum,abs(row['power_residual']))
        if row['modes']!=(2,2):raise RuntimeError('This campaign qualifies open ports only')
        return np.r_[dy,row['numerical_energy_defect_rate']]
    result=solve_ivp(rhs,(0.,.005),np.r_[y,0.],method=method,rtol=1e-9,atol=1e-11,max_step=scale*2e-5)
    if not result.success:raise RuntimeError(result.message)
    end=result.y[:-1,-1];after=c.evaluate(m,end,.05,**switches)[1]
    return dict(cells=n,isolated=isolated,scale=scale,method=method,final=end.tolist(),energy_error=float(after['accounted']+result.y[-1,-1]-before['accounted']),momentum_error=float(max(abs(after['momentum']-before['momentum']))),angular_error=float(max(abs(after['angular_momentum']-before['angular_momentum']))),closure_error=float(max(abs(after['closure']))),power_error=maximum,current=float(end[size]),rotation=end[3:6].tolist(),heats=end[size+3:].tolist(),calls=calls,elapsed_s=time.perf_counter()-begin)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(c.__file__),Path(c.cable.__file__),Path(c.cable.carrier.__file__),Path(c.cable.carrier.reference.__file__),Path(c.cable.directional.__file__),Path(c.cable.directional.flux.__file__),Path(c.geared.__file__),Path(c.reduced_coulomb.__file__),Path(c.reduced_coulomb.modes.__file__),Path('scripts/test_carrier_current_join.py')]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    limits=dict(energy=2e-7,momentum=1e-9,angular=1e-5,closure=1e-9,power=1e-8,endpoint=1e-3,time=1e-6)
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),limits=limits,scope='5 ms EA100 rotating actual current, open clutch/brake, powered and isolated topologies; no hybrid events')))
    rows=[]
    try:
        for isolated in (False,True):
            for n,scale,method in [(8,1.,'DOP853'),(16,1.,'DOP853'),(32,1.,'DOP853'),(32,.5,'DOP853'),(32,.5,'RK45')]:
                row=case(n,isolated,scale,method);rows.append(row);(a.output/f'{isolated}-{n}-{scale}-{method}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k!='final'},flush=True)
        temporal=max(float(np.max(abs(np.array(rows[start+2]['final'])-r['final']))) for start in (0,5) for r in rows[start+3:start+5])
        spatial=max(float(np.max(abs(np.array(rows[start+1]['final'][:24])-rows[start+2]['final'][:24]))) for start in (0,5))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_carrier_current_join'))
        checks={key:max(abs(r[key+'_error']) for r in rows)<limits[key] for key in ('energy','momentum','angular','closure','power')}
        checks.update(endpoint=spatial<limits['endpoint'],time=temporal<limits['time'],heat=all(min(r['heats'])>=0 for r in rows),rotates=all(np.linalg.norm(r['rotation'])>1e-7 for r in rows),current=rows[2]['current']>2. and abs(rows[7]['current'])<2.,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,temporal=temporal,endpoint_spatial=spatial,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
