"""Independent second-order-cone oracle for a frozen friction subproblem."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time
import numpy as np
from scipy import sparse
import clarabel
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_penalty_contact as model
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


def solve(v,mass,n,t,N,dt):
    active=np.flatnonzero(N>0); count=len(active); J=np.zeros((2*count,v.size)); bounds=.2*N[active]*dt
    basis=np.zeros((count,2,3)); basis[:,0,0]=-n[active,1]; basis[:,0,1]=n[active,0]; basis[:,1,2]=1.
    for k,i in enumerate(active):
        J[2*k:2*k+2,3*i:3*i+3]=(1-t[i])*basis[k]
        J[2*k:2*k+2,3*(i+1):3*(i+1)+3]=t[i]*basis[k]
    W=(J/np.repeat(mass,3))@J.T; q=J@v.ravel(); scale=max(bounds)
    cost_scale=max(float(max(abs(q)))*scale,float(max(np.diag(W)))*scale**2,1e-30)
    P=sparse.triu(sparse.csc_matrix(W*scale**2/cost_scale)).tocsc(); A=sparse.lil_matrix((3*count,2*count)); b=np.zeros(3*count)
    for i in range(count): A[3*i+1,2*i]=-1.; A[3*i+2,2*i+1]=-1.; b[3*i]=bounds[i]/scale
    settings=clarabel.DefaultSettings(); settings.verbose=False; settings.tol_gap_abs=1e-14; settings.tol_gap_rel=1e-12; settings.tol_feas=1e-12; settings.max_iter=200; settings.time_limit=10.
    solver=clarabel.DefaultSolver(P,q*scale/cost_scale,A.tocsc(),b,[clarabel.SecondOrderConeT(3) for _ in active],settings)
    solution=solver.solve(); values=np.array(solution.x)*scale; result=v+(J.T@values).reshape(-1,3)/mass[:,None]
    impulse=np.zeros_like(n)
    for k,i in enumerate(active): impulse[i]=values[2*k:2*k+2]@basis[k]
    gradient=W@values+q; projected=values-gradient/np.diag(W); projected=projected.reshape(-1,2)
    projected*=np.minimum(1.,bounds/np.maximum(np.linalg.norm(projected,axis=1),1e-300))[:,None]
    residual=float(max(abs((projected.ravel()-values)*np.diag(W))))
    return result,impulse,{'status':str(solution.status),'solve_s':solution.solve_time,'iterations':solution.iterations,
                           'projected_velocity_residual':residual,'maximum_bound_excess':float(max(np.linalg.norm(values.reshape(-1,2),axis=1)-bounds)),
                           'objective':float(.5*values@W@values+q@values),'active_contacts':count}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--witness',type=Path); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite oracle probe')
    out.mkdir(parents=True); before=manifest(); rows=[]
    if a.witness:
        witness=json.loads(a.witness.read_text()); v=np.array(witness['velocity']); mass=np.array(witness['mass'])
        n=np.array(witness['normals']); t=np.array(witness['weights']); N=np.array(witness['normal_force']); dt=witness['dt']
        oracle,impulse,info=solve(v,mass,n,t,N,dt)
        model.friction(v,mass,n,t,N,.2,dt,1)  # compilation outside timing
        for limit in (100,500,2000,10000,100000):
            start=time.perf_counter(); pv,pi,heat,residual,iterations=model.friction(v,mass,n,t,N,.2,dt,limit)
            rows.append({'limit':limit,'iterations':iterations,'elapsed_s':time.perf_counter()-start,'residual':residual,
                'maximum_velocity_difference':float(max(abs(pv-oracle).ravel())),
                'kinetic_objective_gap':float(.5*np.sum(mass[:,None]*(pv**2-oracle**2))),'heat':heat})
        result={'oracle':info,'comparisons':rows,'source_manifest':before,'sources_unchanged':before==manifest(),
            'witness_sha256':hashlib.sha256(a.witness.read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'clarabel':clarabel.__version__,'scope':'Worst-residual frozen friction solve; optimizer status is not overridden.'}
        (out/'summary.json').write_text(dumps(result)); print(dumps({k:v for k,v in result.items() if k!='source_manifest'})); raise SystemExit(0)
    source=ROOT/'simulation/results/r13-penalty-capstan-stick-solver/summary.json'; report=json.loads(source.read_text())
    for row in report['rows']:
        fixture=json.loads((ROOT/f"simulation/results/r13-fixed-material-capstan-chunked/turns-6.0-mesh-{row['mesh']}-initial.json").read_text())['cable']
        rest=np.array(fixture['reference_lengths']); mass=np.array(fixture['payload_masses']); mass[:-1]+=.5*fixture['density']*rest; mass[1:]+=.5*fixture['density']*rest
        x=np.array(row['final_positions']); v=np.array(row['final_velocity']); _,_,_,n,t,N=model.evaluate(x,rest,fixture['ea'],1e9,.0325); dt=row['dt']/2
        oracle,impulse,info=solve(v,mass,n,t,N,dt); comparisons=[]
        for limit in (100,500,2000,10000):
            start=time.perf_counter(); pv,pi,heat,residual,iterations=model.friction(v,mass,n,t,N,.2,dt,limit)
            comparisons.append({'limit':limit,'iterations':iterations,'elapsed_s':time.perf_counter()-start,'residual':residual,
                'maximum_velocity_difference':float(max(abs(pv-oracle).ravel())),
                'kinetic_objective_gap':float(.5*np.sum(mass[:,None]*(pv**2-oracle**2))),'heat':heat})
        rows.append({'mesh':row['mesh'],'fraction':row['fraction'],'oracle':info,'comparisons':comparisons})
        (out/'partial.json').write_text(dumps({'rows':rows})); print(dumps(rows[-1]),flush=True)
    (out/'summary.json').write_text(dumps({'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),
        'fixture_summary_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'packages':{d.metadata['Name']:d.version for d in importlib.metadata.distributions()},'scope':'Frozen final-state friction problems only; not a dynamic seal.'}))
