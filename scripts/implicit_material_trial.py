"""Stiff-solver candidate on the passive moving-carrier material equations.

Not yet the electrical, clutch or receiver-event integration path.
"""
import argparse,json,sys,time
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.integrate import solve_ivp
from experiments import variational_winding as w,variational_compiled as compiled,variational_environment as e
from scripts import variational_restart as provenance


def solve(m,env,q,v,duration,method='Radau',tolerance=1e-9):
    if method not in ('Radau','DOP853'):raise ValueError('Explicit verification method')
    if env.mechanical!=m or not 0<duration<=.01 or not 0<tolerance<=1e-6:raise ValueError('Bounded matching candidate inputs')
    w.validate(m,q,v);params=compiled.parameters(m);n=m.size
    def rhs(t,y):
        q=np.ascontiguousarray(y[:n]);v=np.ascontiguousarray(y[n:2*n]);force,heat,_=env.evaluate(q,v);acc,_=compiled.evaluate_raw(params,q,v,force)
        return np.concatenate((v,acc,(heat,)))
    y=np.concatenate((q,v,(0.,)));rhs(0.,y);start=time.perf_counter();result=solve_ivp(rhs,(0.,duration),y,method=method,rtol=tolerance,atol=tolerance,dense_output=True)
    if not result.success:raise RuntimeError(result.message)
    errors=[]
    def energy(y):return float(w.kinetic(m,y[:n],y[n:2*n])+w.potential(m,y[:n])+env.potential(y[:n])+y[-1])
    initial=energy(y)
    for state in result.sol(np.linspace(0,duration,101)).T:w.validate(m,state[:n],state[n:2*n]);errors.append(abs(energy(state)-initial))
    return dict(final=result.y[:,-1].tolist(),evaluations=result.nfev,jacobians=result.njev,factorizations=result.nlu,accepted_steps=len(result.t)-1,elapsed=time.perf_counter()-start,max_energy_error=max(errors),method=method,tolerance=tolerance,duration=duration)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    a.output.mkdir(parents=True);rows=[];manifest=provenance.sources();manifest['candidate']=provenance.hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for cells in (2,8,16):
        m=w.Model(cells=cells,ea=6000.);q,v=w.initial(m,length=.3,stretch=1.001);env=e.Environment(m,dissipation=e.dissipation.Parameters(air_density=0.,strain_viscosity=6.));pair=[]
        for method in ('Radau','DOP853'):
            row=solve(m,env,q,v,.0001,method);pair.append(row);print(dict(cells=cells,**{k:x for k,x in row.items() if k!='final'}),flush=True)
        error=float(np.max(abs(np.array(pair[0]['final'])-pair[1]['final'])));rows.append(dict(model=asdict(m),environment=asdict(env),runs=pair,maximum_state_difference=error,passed=error<1e-6 and max(x['max_energy_error'] for x in pair)<1e-6))
        (a.output/'summary.json').write_text(json.dumps(dict(rows=rows,complete=False),indent=2))
    current=provenance.sources();current['candidate']=provenance.hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report=dict(rows=rows,complete=True,passed=all(x['passed'] for x in rows) and manifest==current,sources=manifest,sources_unchanged=manifest==current,scope='Passive 0.1 ms material fixture only; no electrical/static-port/receiver events; no permission to skip integration gates')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)
