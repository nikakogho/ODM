"""Independent conservative linear upper bound for residual-driven motion.

Retains all supported static modes. A positive definite K gives energy bound
0.5 f.T K^-1 f around its shifted equilibrium. The maximum speed of coordinate
i is sqrt((f.T K^-1 f)*(M^-1)[i,i]); position displacement from the original
state is bounded by abs((K^-1 f)[i])+sqrt((f.T K^-1 f)*(K^-1)[i,i]).
This linear conservative bound neither assumes numerical damping nor proves
nonlinear contact stability. Check both derivative steps, symmetry/positive
definiteness and reconstruction; do not erase the failed instantaneous gate.
"""
import argparse,hashlib,time
from pathlib import Path
import numpy as np
from scipy.linalg import eigh
from scripts import artifact_json
from work import n09_swivel_local_candidate as old


def run(folder,output):
    if output.exists():raise ValueError('Fresh residual audit required')
    output.mkdir();began=time.perf_counter();m,e,s,fixed=old.load(folder,196);mm=m.mechanical;q=np.array(s.drive.q);v=np.zeros(mm.size)
    files=[Path(__file__),folder/'196.json',Path(old.__file__),Path(old.base.tangent.__file__)]
    sources={**old.base.probe.initial.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    result=dict(scope=__doc__,sources=sources,passed=False,budget_s=600,position_gate_m=1e-7,velocity_gate_m_s=5e-5,angle_gate_rad=1e-7,yaw_rate_gate_rad_s=1e-5,cases=[])
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        prepared=old.base.tangent.Prepared(m,e,s.drive,fixed);active=prepared.active;chosen=np.r_[1,np.arange(7,7+3*mm.cells),mm.size-7,mm.swivel_index];indices=np.array([list(active).index(i) for i in chosen]);scale=np.ones(len(indices));scale[-1]=1/.03
        mass=prepared.metric(q)[0][np.ix_(indices,indices)];M=mass*scale[:,None]*scale[None,:];f=prepared.force(q,v,0.)[indices]*scale;invM=np.linalg.inv(M)
        for step in (1e-7,5e-8):
            K=np.empty_like(M)
            for j,index in enumerate(chosen):
                if time.perf_counter()-began>600:raise RuntimeError('Residual-bound budget')
                a=q.copy();b=q.copy();a[index]+=step*scale[j];b[index]-=step*scale[j]
                K[:,j]=-(prepared.force(a,v,0.)[indices]-prepared.force(b,v,0.)[indices])*scale/(2*step)
            asym=float(np.linalg.norm(K-K.T)/np.linalg.norm(K));K=(K+K.T)/2;values=eigh(K,M,eigvals_only=True)
            if values[0]<=0 or asym>1e-5:raise ValueError('Stable symmetric conservative stiffness required')
            delta=np.linalg.solve(K,f);invK=np.linalg.inv(K);twice_energy=float(f@delta)
            rate=np.sqrt(twice_energy*np.diag(invM))*scale;position=(abs(delta)+np.sqrt(twice_energy*np.diag(invK)))*scale
            residual=float(np.max(abs(K@delta-f)))
            row=dict(step=step,asymmetry=asym,minimum_frequency_Hz=float(np.sqrt(values[0])/(2*np.pi)),residual_energy_J=.5*twice_energy,position_bound_m=float(max(position[:-1])),velocity_bound_m_s=float(max(rate[:-1])),yaw_bound_rad=float(position[-1]),yaw_rate_bound_rad_s=float(rate[-1]),reconstruction_residual_N=residual)
            row['passed']=row['position_bound_m']<=1e-7 and row['velocity_bound_m_s']<=5e-5 and row['yaw_bound_rad']<=1e-7 and row['yaw_rate_bound_rad_s']<=1e-5 and residual<=1e-12
            result['cases'].append(row);print(row,flush=True)
        result['passed']=all(c['passed'] for c in result['cases'])
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()),static_acceleration_gate_passed=False)
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=600
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','cases')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.input,a.output)['passed'] else 1)
