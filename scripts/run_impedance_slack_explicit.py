"""Independent CFL-bounded integration of the unchanged nonlinear flux."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import impedance_flux_candidate as c


def case(n,sign,scale):
    m=c.material_flux.Material(100.,.2);x=(np.arange(n)+.5)*2*np.pi/n
    g=np.column_stack((1+.03*np.cos(x),.02*np.sin(x),.01*np.cos(2*x)))
    v=sign*np.column_stack((.2*np.sin(x),.1*np.cos(x),.05*np.sin(2*x)))
    initial=np.column_stack((g,v)).ravel();calls=0;started=time.perf_counter()
    def rhs(t,delta):
        nonlocal calls
        calls+=1
        if calls>50000:raise RuntimeError('Declared independent explicit RHS budget')
        return c.derivative(m,2.,delta,initial)
    sol=solve_ivp(rhs,(0,.01),np.zeros_like(initial),method='DOP853',rtol=1e-9,atol=1e-11,max_step=scale*.1*2/n/np.sqrt(m.ea/m.density))
    if not sol.success:raise RuntimeError(sol.message)
    final=(initial+sol.y[:,-1]).reshape(n,6)
    energies=[c.material_flux.batch_inventory(m,0,2.,*((initial+z).reshape(n,6)[:,j:j+3] for j in (0,3)))['energy'] for z in sol.y.T]
    return dict(cells=n,sign=sign,scale=scale,g=final[:,:3].tolist(),v=final[:,3:].tolist(),rhs_calls=calls,elapsed_s=time.perf_counter()-started,maximum_energy_increase=float(max(np.diff(energies))),numerical_energy_loss=float(energies[0]-energies[-1]),final_slack=int(sum(np.linalg.norm(final[:,:3],axis=1)<1)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True);files=[Path(__file__),Path(c.__file__),Path(c.material_flux.__file__),Path('scripts/implicit_flux_trial.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};(q.output/'manifest.json').write_text(json.dumps(sources,indent=2));rows=[]
    try:
        for sign in (-1,1):
            for n in (128,256,512):
                for scale in (1.,.5) if n==512 else (1.,):
                    r=case(n,sign,scale);rows.append(r);(q.output/f'{sign}-{n}-{scale}.json').write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items() if k not in ('g','v')},flush=True)
        pairs=[];temporal=[];cross=[];inputs={}
        for sign in (-1,1):
            selected=[r for r in rows if r['sign']==sign]
            pairs.append([{k:float(np.max(abs(np.asarray(a[k])-np.asarray(b[k]).reshape(a['cells'],2,3).mean(axis=1)))) for k in ('g','v')} for a,b in zip(selected[:2],selected[1:3])])
            temporal.append(max(float(np.max(abs(np.asarray(selected[-1][k])-selected[-2][k]))) for k in ('g','v')))
            # Independent Radau endpoint, same operator and initial conditions.
            path=Path(f'work/r12-impedance-slack-v3/{sign}-256-tight.json');prior=json.loads(path.read_text());manifest=json.loads((path.parent/'manifest.json').read_text())['sources']
            if any(manifest[str(f.resolve())]!=sources[str(f.resolve())] for f in files[1:]):raise ValueError('Prior operator sources do not match')
            inputs[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest();cross.append(max(float(np.max(abs(np.asarray(selected[1][k])-prior[k]))) for k in ('g','v')))
        checks=dict(spatial=all(r[-1]['g']<.005 and r[-1]['v']<.02 for r in pairs),decreasing=all(r[1][k]<r[0][k] for r in pairs for k in ('g','v')),temporal=max(temporal)<1e-5,cross_solver=max(cross)<1e-5,energy=all(r['maximum_energy_increase']<1e-9 for r in rows),mixed=all(0<r['final_slack']<r['cells'] for r in rows),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,pairs=pairs,temporal_errors=temporal,cross_solver_errors=cross,prior_inputs=inputs,scope='Same 10 ms finite-amplitude periodic problem, unchanged flux; independent CFL-bounded solver, no coupled-system qualification.')
        (q.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_rows=len(rows)),indent=2));raise
