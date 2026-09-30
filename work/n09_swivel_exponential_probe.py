"""Restricted frozen-linear exponential diagnostic; not a runtime replacement."""
import argparse
from dataclasses import replace,asdict
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy.linalg import expm
from scripts import artifact_json,n09_routed_checkpoint as legacy
from work import n09_swivel_loaded_initial as initial,n09_swivel_held_jacobian as tangent
a=initial.a


def operators(A,h):
    n=len(A)
    if A.shape!=(n,n) or not np.all(np.isfinite(A)) or not np.isfinite(h) or h<=0:raise ValueError('Finite linear generator and positive step required')
    B=np.zeros((3*n,3*n));B[:n,:n]=A;B[:n,n:2*n]=np.eye(n);B[n:2*n,2*n:]=np.eye(n)
    E=expm(B*h)
    return E[:n,:n],E[:n,n:2*n],E[:n,2*n:]/h


def step(A,ops,u,remainder):
    E,P,Q=ops;n0=remainder(u);predict=E@u+P@n0
    return predict+Q@(remainder(predict)-n0)


def run(input_path,output):
    if output.exists():raise ValueError('Fresh exponential diagnostic required')
    output.mkdir(parents=True);began=time.perf_counter()
    def sources():return {**initial.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,tangent.__file__)}}
    before=sources();result=dict(passed=False,source_manifest=before,input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),scope=__doc__,runtime_adopted=False)
    try:
        saved=json.loads(input_path.read_bytes());c,m,e,s,fixed,_=initial.seed()
        if artifact_json.normalize(asdict(m.mechanical))!=saved['model']['mechanical'] or artifact_json.normalize(asdict(m.electrical))!=saved['model']['electrical']:
            raise ValueError('Original declared mechanical/electrical fixture required')
        e=a.restart.restore(legacy.native_template(e),saved['environment'])
        q=np.array(saved['state']['drive']['q']);v=np.zeros(m.mechanical.size)
        rest=replace(s.drive,q=tuple(q),v=tuple(v),mode='brake',isolated=True)
        base,rhs,finish=a.d.interval(m,rest,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        prepared=tangent.Prepared(m,e,rest,fixed);A=prepared.evaluate(rest,False)
        if A.shape!=(len(base),len(base)):raise ValueError('Exact current RHS/linearization layout required')
        u0=np.zeros_like(base);u0[rhs.coordinate_count+list(prepared.active).index(m.mechanical.swivel_index)]=1.
        start=replace(s,drive=finish(base+u0,0.,check=False),modes=(2,0));energy=a.energy(m,e,start)
        def remaining(u):
            if time.perf_counter()-began>300:raise RuntimeError('Exponential diagnostic 300 s budget')
            return rhs(base+u)-A@u
        eigen=np.linalg.eigvals(A)
        result['linearization']=dict(maximum_eigenvalue_real=float(max(eigen.real)),minimum_eigenvalue_real=float(min(eigen.real)),
            maximum_eigenvalue_imag=float(max(abs(eigen.imag))),initial_remainder_norm=float(np.linalg.norm(remaining(u0))))
        cases=[];result['cases']=cases
        for h in (.001,.0005,.00025):
            ops=operators(A,h);u=u0.copy();history=[];calls=0;maximum_energy=0.;maximum_brake=0.
            case=dict(step_s=h,history=history,completed=False);cases.append(case)
            try:
                for k in range(round(.02/h)+1):
                    t=k*h;drive=finish(base+u,t,check=False);state=replace(start,drive=drive)
                    error=abs(a.energy(m,e,state)-energy);maximum_energy=max(maximum_energy,error)
                    rhs(base+u);maximum_brake=max(maximum_brake,abs(float(rhs.last_reactions.get('brake',float('inf')))))
                    history.append(dict(time_s=t,q=drive.q,v=drive.v,energy_error_J=error,environment_heat_J=drive.environment_heat))
                    if not np.all(np.isfinite(u)) or error>1e-3:raise RuntimeError('Diagnostic blowup/1 mJ investigation guard')
                    if k<round(.02/h):u=step(A,ops,u,remaining);calls+=2
                case['completed']=True
            except Exception as error:case['failure']=repr(error)
            case.update(maximum_energy_error_J=maximum_energy,maximum_sampled_brake_Nm=maximum_brake,rhs_remainder_calls=calls)
            print(dict(step_s=h,completed=case['completed'],last_time_s=history[-1]['time_s'] if history else None,energy_error_J=maximum_energy),flush=True)
            if time.perf_counter()-began>300:break
        comparisons=[]
        for coarse,fine in zip(cases,cases[1:]):
            if not coarse['completed'] or not fine['completed']:
                comparisons.append(dict(passed=False,reason='Incomplete declared step experiment'));continue
            x=coarse['history'];y=fine['history'][::2]
            qe=float(max(np.max(abs(np.array(r['q'])-s['q'])) for r,s in zip(x,y)))
            ve=float(max(np.max(abs(np.array(r['v'])-s['v'])) for r,s in zip(x,y)))
            comparisons.append(dict(max_coordinate_error=qe,max_rate_error=ve,passed=qe<=1e-5 and ve<=1e-3))
        result.update(cases=cases,comparisons=comparisons,initial_energy_J=energy,
            passed=len(cases)==3 and all(c['passed'] for c in comparisons) and all(c['completed'] and c['maximum_energy_error_J']<=1e-6 and c['maximum_sampled_brake_Nm']<=145 for c in cases),
            unqualified=['independent dense heat quadrature','between-sample capacity events','nonlinear contact transitions','spatial refinement','moving material'])
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=before==sources());result['passed'] &= result['sources_unchanged']
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('source_manifest','cases')}),flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.input,args.output)['passed'] else 1)
