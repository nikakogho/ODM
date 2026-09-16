"""Evolving directional-face ALE inventory, payout and retrieval screen."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import impedance_ale_candidate as a


def case(n,sign,scale):
    m=a.Model(cells=n,winding=a.base.storage.Winding());y=a.initial(m,speed=.2*sign,gradient=(1.01,0.,0.))
    x=(np.arange(n)+.5)/n;g=y[14:14+3*n].reshape(n,3);g[:,1]=.01*np.sinc(1/n)*np.cos(2*np.pi*x)
    y[8:11]=y[:3]+y[6]/n*sum(g);y[14+3*n:].reshape(n,3)[:,1]=.05*np.sin(np.pi*x)
    before=a.evaluate(m,y)[1];start=time.perf_counter();minimum=0.;calls=0
    def rhs(t,z):
        nonlocal calls,minimum
        calls+=1
        if calls>100000:raise RuntimeError('Declared ALE screen budget')
        dy,row=a.evaluate(m,z[:-1]);minimum=min(minimum,row['numerical_energy_defect_rate']);return np.r_[dy,row['numerical_energy_defect_rate']]
    result=solve_ivp(rhs,(0,.05),np.r_[y,0.],method='DOP853',rtol=1e-9,atol=1e-11,max_step=scale*.1/(n*np.sqrt(m.material.ea/m.material.density)))
    if not result.success:raise RuntimeError(result.message)
    z=result.y[:-1,-1];after=a.evaluate(m,z)[1]
    return dict(cells=n,sign=sign,scale=scale,final_state=z.tolist(),energy_residual=float(after['energy']+result.y[-1,-1]-before['energy']),momentum_error=float(np.max(abs(after['momentum']-before['momentum']))),closure_error=float(np.max(abs(after['closure']))),mass_error=float(after['total_mass']-before['total_mass']),numerical_defect=float(result.y[-1,-1]),minimum_trial_defect=minimum,paid_length=float(z[6]),payout_speed=float(z[7]),elapsed_s=time.perf_counter()-start,rhs_calls=calls)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True);files=[Path(__file__),Path(a.__file__),Path(a.base.__file__),Path(a.base.f.__file__),Path(a.base.storage.__file__),Path(a.flux.__file__),Path('scripts/implicit_flux_trial.py'),Path('scripts/test_impedance_ale_candidate.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};(q.output/'manifest.json').write_text(json.dumps(sources,indent=2));rows=[]
    try:
        for sign in (-1,1):
            for n in (16,32,64):
                for scale in (1.,.5):
                    row=case(n,sign,scale);rows.append(row);(q.output/f'{sign}-{n}-{scale}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k!='final_state'},flush=True)
        temporal=max(float(np.max(abs(np.asarray(x['final_state'])-y['final_state']))) for x,y in zip(rows[::2],rows[1::2]))
        spatial=[]
        for sign in (-1,1):
            r=[r for r in rows if r['sign']==sign and r['scale']==.5]
            spatial.append(float(np.max(abs(np.asarray(r[-1]['final_state'][:14])-r[-2]['final_state'][:14]))))
        with (q.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_impedance_ale_candidate'))
        checks=dict(energy=max(abs(r['energy_residual']) for r in rows)<1e-8,momentum=max(r['momentum_error'] for r in rows)<1e-10,closure=max(r['closure_error'] for r in rows)<1e-10,mass=all(r['mass_error']==0 for r in rows),passive=min(r['minimum_trial_defect'] for r in rows)>-1e-8,temporal=temporal<1e-6,spatial_endpoint=max(spatial)<.002,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,temporal_error=temporal,spatial_endpoint_errors=spatial,tests_run=tests.testsRun,scope='50 ms EA100 N translating annular-reel ALE component, no current/controller, guide/contact, gravity, full body or physical validation.')
        (q.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_rows=len(rows)),indent=2));raise
