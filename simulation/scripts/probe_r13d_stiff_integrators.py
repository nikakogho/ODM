"""Manufactured loaded-equilibrium perturbation: nonlinear stiff solver probe.

The constant generalized balancing loads are numerical test actuators, not a
wearable design or supported-person simulation. All material coordinates evolve.
"""
from dataclasses import replace,asdict
import argparse
import hashlib
from pathlib import Path
import sys
import time
import numpy as np
from scipy.integrate import solve_ivp
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_storage_chain import fixture
from simulation.scripts.run_regression import manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evaluation-budget',type=int,default=1500)
    parser.add_argument('--seconds-budget',type=float,default=45.)
    args=parser.parse_args(); out=args.output
    if args.evaluation_budget<1 or not np.isfinite(args.seconds_budget) or args.seconds_budget<=0: raise SystemExit('Invalid probe budget')
    if out.exists(): raise SystemExit('Refusing to overwrite integrator probe')
    out.mkdir(parents=True); before=manifest(); model,state=fixture(stretch=1+100./2.5e6)
    model=replace(model,cable=replace(model.cable,ea=2.5e6,density=.015),storage=replace(model.storage,density=.015),numerical_backend='compiled')
    force=-m.evaluate(model,state)['unconstrained_rhs']; v=np.zeros(len(state.v)); v[6]=.001
    state=m.consistent_state(model,state.q,v); n=len(state.q); duration=20e-6
    initial=m.evaluate(model,state,force)['energy']; y=np.r_[state.q,state.v,0.,0.]
    def unpack(t,z): return m.State(tuple(map(float,z[:n])),tuple(map(float,z[n:2*n])),float(t),float(z[-2]),float(z[-1]))
    inputs={'model':asdict(model),'state':asdict(state),'constant_generalized_balancing_force':force,'duration':duration,
            'evaluation_budget':args.evaluation_budget,'seconds_budget':args.seconds_budget,
            'source_manifest':before,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Manufactured numerical equilibrium, not a physical support/controller arrangement.'}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for method in ('DOP853','Radau'):
        for rtol in (1e-8,1e-10):
            counter=[0]; begin=time.perf_counter(); failure=None; row={}
            def rhs(t,z):
                if counter[0]>=args.evaluation_budget or time.perf_counter()-begin>args.seconds_budget:
                    raise RuntimeError('probe computation budget exhausted')
                counter[0]+=1; current=unpack(t,z); result=m.evaluate(model,current,force)
                return np.r_[current.v,result['acceleration'],result['power'],result['constraint_power']]
            try:
                result=solve_ivp(rhs,(0.,duration),y,method=method,rtol=rtol,atol=rtol*1e-3,max_step=5e-6)
                if not result.success: raise RuntimeError(result.message)
                final=unpack(duration,result.y[:,-1]); data=m.evaluate(model,final,force)
                row={'final':result.y[:,-1],'energy_error':data['energy']-final.work-final.constraint_work-initial,
                     'constraint_gap':data['constraint_gap'],'constraint_speed':data['constraint_speed'],
                     'normal':data['minimum_normal_per_length'],'accepted_steps':len(result.t)-1,'reported_nfev':result.nfev,'njev':getattr(result,'njev',None)}
            except Exception as exc: failure={'type':type(exc).__name__,'reason':str(exc)}
            row.update(method=method,rtol=rtol,failure=failure,actual_force_evaluations=counter[0],elapsed_s=time.perf_counter()-begin)
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
            print(dumps({k:v for k,v in row.items() if k!='final'}),flush=True)
    complete=all(r['failure'] is None for r in rows)
    difference=float(np.max(abs(rows[1]['final']-rows[3]['final']))) if complete else None
    report={'rows':rows,'complete':complete,'fine_cross_solver_difference':difference,'R13_complete':False,
            'inputs_unchanged':before==manifest(),'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'Probe only: no switched topology, static contact, supported body, long-duration performance or restart qualification.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8'); print(dumps({'complete':complete,'fine_cross_solver_difference':difference}))
