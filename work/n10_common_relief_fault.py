"""Fresh supported 120 kg held-load regulator failure in the shared runtime.

All four supply valves remain closed. Charge for 0.2 s, then fail the
regulator open for 0.1 s without resetting any physical store. Pressure
termination is a failed device outcome, never a successful protection claim.
"""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import n10_service_actuation as act,run_n10_sink_service as service,artifact_json


def sources():
    return {**service.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,act.__file__)}}


def fixture(case,volume=.00005):
    c=service.core;m,env,state,fixed,_=act.bank_fixture(service.fixture)
    from scripts import n10_relief_port as relief
    p=None if case=='unprotected' else relief.Parameters()
    if case=='slow':p=replace(p,time_constant_s=.02)
    if case=='small':p=replace(p,area_m2=8e-6)
    supply=m.caliper_bank.supply
    m=replace(m,caliper_bank=replace(m.caliper_bank,relief=p,supply=replace(supply,caliper=replace(supply.caliper,reservoir_volume=volume))))
    s=replace(state.drive,isolated=True,mode='brake',bank_state=tuple(c.d.bank_law.initial(m.caliper_bank,c.d.bank_gravity(m,state.drive.q))),bank_relief_fault='closed' if case=='closed' else 'healthy')
    state=c.h.State(s,(2,0))
    check=c.guards.holding_ready(m,env,state,fixed)
    if not check['passed']:raise ValueError('Actual brake-only initial hold required')
    return m,env,state,fixed,check


def probe(case,tol,output,budget=600.,volume=.00005):
    c=service.core;began=time.perf_counter();m,env,state,fixed,hold=fixture(case,volume)
    initial=state;energy=c.h.accounted(m,state)+env.potential(state.drive.q)
    mass=c.d.bank_law.mass_accounted(m.caliper_bank,state.drive.bank_state)
    samples=[];intervals=[];fault=None;failure=None;event=None
    def record(s):
        samples.append(dict(time_s=s.drive.time,state=asdict(s),
            energy_error_J=c.h.accounted(m,s)+env.potential(s.drive.q)-energy,
            mass_error_kg=c.d.bank_law.mass_accounted(m.caliper_bank,s.drive.bank_state)-mass,
            pressure_margins_Pa=c.d.bank_law.pressure_margins(m.caliper_bank,s.drive.bank_state).tolist()))
    record(state)
    try:
        while state.drive.time<.3-1e-12:
            if time.perf_counter()-began>budget:raise RuntimeError('Declared 600-second case review budget')
            now=state.drive.time
            if now>=.2-1e-12 and fault is None:
                before=asdict(state);state=replace(state,drive=replace(state.drive,bank_regulator_fault='open'))
                after=asdict(state);after['drive']['bank_regulator_fault']='healthy'
                if before!=after:raise ValueError('Fault may not reset a physical store')
                fault=dict(before=before,after=asdict(state));record(state)
            end=min(.2 if fault is None else .3,now+.02)
            grid=np.linspace(0.,end-now,21)[1:]
            state,row=c.stiff.advance(m,env,state,end-now,fixed=fixed,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tol,maximum_step=.001,sample_times=grid,on_sample=record)
            intervals.append(row);record(state)
            if row['event']:event=row['event'];break
            if state.drive.time<=now:raise RuntimeError('No physical time progress')
        print(dict(case=case,tolerance=tol,time_s=state.drive.time,event=event,elapsed_s=time.perf_counter()-began),flush=True)
    except Exception as error:failure=repr(error)
    numerical=dict(no_solver_failure=failure is None,charged_prefix=fault is not None,
        energy=max(abs(x['energy_error_J']) for x in samples)<=1e-5,
        mass=max(abs(x['mass_error_kg']) for x in samples)<=1e-10,
        held=max(abs(x['state']['drive']['q'][6]-initial.drive.q[6]) for x in samples)<=.001,
        expected_event=event is None or event=='bank_manifold_overpressure')
    row=dict(case=case,tolerance=tol,initial=asdict(initial),model=asdict(m),fixed=fixed,holding_guard=hold,
        final=asdict(state),fault_join=fault,intervals=intervals,samples=samples,failure=failure,event=event,
        numerical_checks=numerical,numerically_valid=all(numerical.values()),
        survived=failure is None and event is None and abs(state.drive.time-.3)<1e-10,
        maximum_sampled_gauge_Pa=(m.caliper_bank.maximum_gauge_pressure_Pa-np.min([x['pressure_margins_Pa'] for x in samples],axis=0)).tolist(),
        elapsed_s=time.perf_counter()-began)
    (output/(case+'-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
    return row


def comparison(a,b):
    checks={'same_model':dict(passed=a['model']==b['model'])}
    for key,gate in (('q',1e-5),('v',1e-4),('circuit',1e-4),('thermal_energy',.001),('thermal_export',.001),('drive_loss_heat',.001)):
        error=max(abs(np.asarray(a['final']['drive'][key])-np.asarray(b['final']['drive'][key])),default=0.)
        checks[key]=dict(error=float(error),gate=gate,passed=error<=gate)
    x=np.asarray(a['final']['drive']['bank_state']);y=np.asarray(b['final']['drive']['bank_state']);k=a['model']['caliper_bank']['supply']['count'];limits=np.full(len(x),.001)
    limits[[0,2]+[j for i in range(k) for j in (5+8*i,9+8*i)]]=1e-8
    limits[[7+8*i for i in range(k)]]=1e-6;limits[[8+8*i for i in range(k)]]=1e-4
    if a['model']['caliper_bank']['relief'] is not None:
        valve_end=6+11*k
        limits[valve_end:valve_end+3]=[1e-5,1e-8,.001]
    checks['bank']=dict(max_normalized_error=float(max(abs(x-y)/limits)),passed=bool(np.all(abs(x-y)<=limits)))
    checks['modes']=dict(passed=a['final']['modes']==b['final']['modes'])
    checks['pressure']=dict(passed=bool(max(abs(np.asarray(a['samples'][-1]['pressure_margins_Pa'])-np.asarray(b['samples'][-1]['pressure_margins_Pa'])))<=1.))
    return dict(checks=checks,passed=all(r['passed'] for r in checks.values()))


def run(output,cases,volume=.00005):
    if output.exists():raise ValueError('Fresh output required')
    if not cases or len(set(cases))!=len(cases) or any(c not in ('nominal','unprotected','slow','small','closed') for c in cases):raise ValueError('Declared unique cases required')
    if volume not in (.00005,.0001,.0002,.0004):raise ValueError('Screened manifold volume required')
    output.mkdir();manifest=sources();began=time.perf_counter()
    protocol=dict(scope=__doc__,sources=manifest,cases=cases,tolerances=[1e-7,1e-8],case_budget_s=600,campaign_budget_s=1800,
        manifold_volume_m3=volume,charge_s=.2,fault_end_s=.3,event_gate_s=1e-5,energy_gate_J=1e-5,mass_gate_kg=1e-10,hardware_qualified=False)
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');results=[]
    for case in cases:
        if time.perf_counter()-began>1800:break
        rows=[probe(case,tol,output,volume=volume) for tol in protocol['tolerances']]
        a,b=rows;event_error=abs(a['final']['drive']['time']-b['final']['drive']['time'])
        # Only compare equal-time continuous endpoints; failed terminal roots
        # are compared by event identity/time, not mismatched physical clocks.
        agreement=a['event']==b['event'] and a['survived']==b['survived'] and event_error<=1e-5
        endpoint=comparison(a,b);agreement &= endpoint['passed']
        results.append(dict(case=case,numerically_valid=all(r['numerically_valid'] for r in rows) and agreement,survived=all(r['survived'] for r in rows),event=a['event'],event_time_error_s=event_error,bank_endpoint_max_difference=endpoint))
    unchanged=manifest==sources();result=dict(cases=results,sources_unchanged=unchanged,elapsed_s=time.perf_counter()-began,
        passed=len(results)==len(cases) and all(r['numerically_valid'] for r in results) and unchanged and time.perf_counter()-began<=1800,
        scope=__doc__,hardware_qualified=False)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--cases',nargs='+',default=['nominal','unprotected']);p.add_argument('--volume',type=float,default=.00005);a=p.parse_args()
    raise SystemExit(0 if run(a.output,a.cases,a.volume)['passed'] else 1)
