"""Bounded Radau error/Newton attribution, not an accepted motion campaign.

Wrap diagnostic callbacks without changing SciPy formulas. Compare uniform
units against the existing held-guide velocity allocation, extended explicitly
to free yaw. Capacity and heat acceptance are intentionally NOT inferred from
this raw ODE investigation. Each case gets 30 seconds after one warm-up.
"""
from pathlib import Path
from dataclasses import replace
import argparse,hashlib,sys,time
import numpy as np
from scipy.integrate._ivp import radau
from scripts import artifact_json,physical_increment_jacobian as jac
from work import n09_swivel_loaded_probe as loader
a=loader.a


def names(mm,active,total):
    result=[]
    for prefix in ('q','v'):
        for i in active:
            name=('carrier_'+str(i) if i<6 else 'material' if i==6 else 'guide_spin' if i==mm.guide_index else 'swivel_yaw' if i==mm.swivel_index else 'motor' if i==mm.size-2 else 'gear' if i==mm.size-1 else 'person_'+str(i-(mm.size-8)) if i>=mm.size-8 else 'node_'+str((i-7)//3)+'_'+'xyz'[(i-7)%3])
            result.append(prefix+'_'+name)
    result.extend('circuit_heat_'+str(i) for i in range(total-len(result)))
    return result


def run(m,e,s,fixed,allocation):
    mm=m.mechanical;v=np.array(s.drive.v);v[mm.swivel_index]=1.;s=replace(s,drive=replace(s.drive,v=tuple(v)))
    origin,physical,finish=a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
    n=physical.coordinate_count;active=a.d.ports.Sticking(mm,np.array(s.drive.q),v,brake=True,fixed=fixed).active;labels=names(mm,active,len(origin))
    atol=np.full(len(origin),1e-9)
    if allocation=='held_units':
        atol[n:2*n]=1e-7;atol[n+list(active).index(mm.guide_index)]=1e-4
    began=time.perf_counter();counts=dict(rhs=0,jacobian=0);phase='rhs';steps=[];norms=[];newtons=[];failure=None
    def fun(t,change):
        counts[phase]+=1
        if time.perf_counter()-began>30:raise RuntimeError('30 second forensic case budget')
        return physical(origin+change)
    def derivative(t,z):
        nonlocal phase
        phase='jacobian'
        try:return jac.evaluate(fun,t,z,origin,1e-6)
        finally:phase='rhs'
    old_norm=radau.norm;old_solve=radau.solve_collocation_system
    def norm(x):
        value=old_norm(x)
        if sys._getframe(1).f_code.co_name=='_step_impl':
            order=np.argsort(abs(x))[-5:][::-1];norms.append(dict(value=float(value),dominant=[dict(state=labels[i],scaled_error=float(x[i])) for i in order]))
        return value
    def collocation(*args,**kwargs):
        result=old_solve(*args,**kwargs);newtons.append(dict(converged=bool(result[0]),iterations=int(result[1]),rate=None if result[3] is None else float(result[3])));return result
    radau.norm=norm;radau.solve_collocation_system=collocation;solver=None
    try:
        solver=radau.Radau(fun,0.,np.zeros_like(origin),.002,rtol=1e-7,atol=atol,max_step=.001,jac=derivative)
        while solver.status=='running':
            before=solver.t;solver.step();steps.append(dict(t=float(solver.t),dt=float(solver.t-before),error_norm=float(solver.error_norm_old),nfev=solver.nfev,njev=solver.njev))
    except Exception as error:failure=repr(error)
    finally:radau.norm=old_norm;radau.solve_collocation_system=old_solve
    top={}
    for row in norms:
        if row['dominant']:
            name=row['dominant'][0]['state'];top[name]=top.get(name,0)+1
    return dict(allocation=allocation,failure=failure,raw_ode_completed=bool(solver is not None and solver.status=='finished'),accepted_campaign=False,
        internal_time_s=0. if solver is None else float(solver.t),counts=counts,steps=steps,error_estimates=norms,newton_attempts=newtons,
        most_frequent_largest_error_components=sorted(top.items(),key=lambda x:-x[1])[:12],failed_newton_attempts=sum(not r['converged'] for r in newtons),
        total_newton_attempts=len(newtons),wall_s=time.perf_counter()-began,atol=atol)


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh forensic output required')
    before=loader.initial.sources();c,m,e,s,fixed=loader.load(args.initial);began=time.perf_counter()
    y,rhs,_=a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    warm=time.perf_counter()-began;args.output.mkdir();rows=[]
    for allocation in ('uniform','held_units'):
        row=run(m,e,s,fixed,allocation);rows.append(row);(args.output/(allocation+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
        print(artifact_json.dumps({k:v for k,v in row.items() if k not in ('steps','error_estimates','newton_attempts','atol')}),flush=True)
    (args.output/'summary.json').write_text(artifact_json.dumps(dict(scope=__doc__,cases=[{k:v for k,v in r.items() if k not in ('steps','error_estimates','newton_attempts','atol')} for r in rows],
        warm_s=warm,sources=before,sources_unchanged=before==loader.initial.sources(),driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        input_sha256=hashlib.sha256(args.initial.read_bytes()).hexdigest(),physical_parameters_changed=False,dynamic_qualification=False)),encoding='utf-8')


if __name__=='__main__':main()
