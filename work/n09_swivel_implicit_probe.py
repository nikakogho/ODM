"""Restricted fully implicit held-yaw diagnostic, never a runtime default."""
import argparse
from dataclasses import replace,asdict
import hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_loaded_initial as initial,n09_swivel_held_jacobian as tangent
a=initial.a
A=np.array([[5/12,-1/12],[3/4,1/4]])


def step(rhs,jac,y,h,scale,*,limit=16,guess=None):
    """Two-stage Radau IIA, full stage-state Newton, stiffly accurate endpoint."""
    if not h>0 or scale.shape!=y.shape or np.any(scale<=0):raise ValueError('Positive step and explicit nonlinear error units required')
    n=len(y);z=np.zeros((2,n)) if guess is None else np.asarray(guess,dtype=float)-y;identity=np.eye(2*n);factor=None;last=float('inf')
    if z.shape!=(2,n) or not np.all(np.isfinite(z)):raise ValueError('Finite two-stage predictor required')
    for iteration in range(limit):
        f=np.array([rhs(y+r) for r in z]);residual=z-h*A@f
        error=float(np.max(abs(residual)/scale))
        if not np.isfinite(error):raise RuntimeError('Nonfinite nonlinear stages')
        if error<=1.:return y+z[-1],dict(iterations=iteration,residual_scaled=error)
        if factor is None or error>last*.7:
            J=[jac(y+r) for r in z]
            matrix=identity.copy()
            for i in range(2):
                for j in range(2):matrix[i*n:(i+1)*n,j*n:(j+1)*n]-=h*A[i,j]*J[j]
            factor=lu_factor(matrix)
        update=lu_solve(factor,-residual.ravel()).reshape(2,n)
        # A real residual line search, not clipping physical state or heat.
        accepted=False
        for damping in (1.,.5,.25,.125,.0625):
            trial=z+damping*update
            ftrial=np.array([rhs(y+r) for r in trial]);err=float(np.max(abs(trial-h*A@ftrial)/scale))
            if np.isfinite(err) and err<error:z=trial;accepted=True;break
        if not accepted:raise RuntimeError('Nonlinear stage line search failed: '+str(error))
        last=error
    raise RuntimeError('Nonlinear stage iteration limit: '+str(last))


def run(input_path,output):
    if output.exists():raise ValueError('Fresh implicit probe required')
    output.mkdir(parents=True);began=time.perf_counter()
    def sources():return {**initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,tangent.__file__)}}
    before=sources();result=dict(passed=False,source_manifest=before,input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),scope=__doc__,runtime_adopted=False)
    try:
        saved=json.loads(input_path.read_bytes());c,m,e,s,fixed,_=initial.seed()
        if artifact_json.normalize(asdict(m.mechanical))!=saved['model']['mechanical'] or artifact_json.normalize(asdict(m.electrical))!=saved['model']['electrical']:raise ValueError('Unchanged physical fixture required')
        e=a.restart.restore(legacy.native_template(e),saved['environment'])
        rest=replace(s.drive,q=tuple(saved['state']['drive']['q']),v=tuple(np.zeros(m.mechanical.size)),mode='brake',isolated=True)
        base,physical,finish=a.d.interval(m,rest,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        prepared=tangent.Prepared(m,e,rest,fixed);n=physical.coordinate_count
        y0=np.zeros_like(base);y0[n+list(prepared.active).index(m.mechanical.swivel_index)]=1.
        start=replace(s,drive=finish(base+y0,0.,check=False),modes=(2,0));energy=a.energy(m,e,start)
        calls=0
        def budget():
            if time.perf_counter()-began>300:raise RuntimeError('Implicit probe 300 s review budget')
        def rhs(y):
            nonlocal calls
            budget();calls+=1;return physical(base+y)
        def jac(y):
            budget();return prepared.evaluate(finish(base+y,0.,check=False),False,before_force=budget)
        scale=np.full(len(y0),1e-11);scale[:n]=1e-12;scale[n:2*n]=1e-8
        rest_jac=prepared.evaluate(rest,False,before_force=budget);rest_force=rhs(np.zeros_like(y0))
        cases=[];result['cases']=cases
        for h in (.001,.0005,.00025):
            y=y0.copy();history=[];stats=[];case=dict(step_s=h,completed=False,history=history,steps=stats);cases.append(case)
            predictor=lu_factor(np.eye(2*len(y0))-h*np.kron(A,rest_jac))
            try:
                for k in range(round(.02/h)+1):
                    t=k*h;drive=finish(base+y,t,check=False);state=replace(start,drive=drive)
                    error=abs(a.energy(m,e,state)-energy);rhs(y);brake=abs(float(physical.last_reactions.get('brake',float('inf'))))
                    history.append(dict(time_s=t,q=drive.q,v=drive.v,energy_error_J=error,environment_heat_J=drive.environment_heat,brake_Nm=brake))
                    if not np.all(np.isfinite(y)) or error>1e-3:raise RuntimeError('Diagnostic blowup/1 mJ investigation guard')
                    if k<round(.02/h):
                        # Rest-linear stages only seed Newton. Acceptance still
                        # requires the original nonlinear stage residual.
                        guess=lu_solve(predictor,(np.tile(y,(2,1))+h*A@np.tile(rest_force,(2,1))).ravel()).reshape(2,len(y))
                        y,row=step(rhs,jac,y,h,scale,guess=guess);stats.append(row)
                case['completed']=True
            except Exception as error:case['failure']=repr(error)
            case['maximum_energy_error_J']=max((r['energy_error_J'] for r in history),default=float('inf'))
            print(dict(step_s=h,completed=case['completed'],last_time_s=history[-1]['time_s'] if history else None,energy_error_J=case['maximum_energy_error_J'],failure=case.get('failure')),flush=True)
            if time.perf_counter()-began>300:break
        comparisons=[]
        for coarse,fine in zip(cases,cases[1:]):
            if not coarse['completed'] or not fine['completed']:comparisons.append(dict(passed=False,reason='Incomplete declared experiment'));continue
            x=coarse['history'];z=fine['history'][::2]
            qe=float(max(np.max(abs(np.array(r['q'])-u['q'])) for r,u in zip(x,z)))
            ve=float(max(np.max(abs(np.array(r['v'])-u['v'])) for r,u in zip(x,z)))
            comparisons.append(dict(max_coordinate_error=qe,max_rate_error=ve,passed=qe<=1e-5 and ve<=1e-3))
        result.update(comparisons=comparisons,initial_energy_J=energy,rhs_calls=calls,
            passed=len(cases)==3 and all(c['passed'] for c in comparisons) and all(c['completed'] and c['maximum_energy_error_J']<=1e-6 and max(r['brake_Nm'] for r in c['history'])<=145 for c in cases),
            unqualified=['dense heat quadrature','between-sample events','spatial refinement','moving material'])
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=before==sources());result['passed'] &= result['sources_unchanged']
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('source_manifest','cases')}),flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.input,args.output)['passed'] else 1)
