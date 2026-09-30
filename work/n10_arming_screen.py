"""Bounded two-active-caliper arming study; supported external-50V bench only.

Continuous stores across a declared charge/release schedule. Not the common
mechanical mission, not a measured delay or permission to change a fixed goal.
"""
import argparse,hashlib,time,math
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import artifact_json
from work import n10_wall_charging_screen as base
from work import n10_active_bank as active_bank


def ready(p,y):
    margins=base.bank.pressure_margins(p,y)
    pressures=p.maximum_gauge_pressure_Pa-margins[1:]
    return dict(clearance=bool(min(y[7+8*i] for i in p.active_calipers)>=1e-5),
        release_pressure=bool(min(pressures[list(p.active_calipers)])>=p.minimum_release_gauge_pressure_Pa),
        pressure_boundary=bool(min(margins)>0.),zero_capacity=base.bank.capacity(p,y)==0.)


def parameters(inlet_area):
    if not math.isfinite(inlet_area) or not 1e-7<=inlet_area<=1e-6:raise ValueError('Declared caliper inlet-area range required')
    p=base.parameters(next(c for c in base.CASES if c['name']=='medium_throttled'))
    return replace(p,supply=replace(p.supply,caliper=replace(p.supply.caliper,supply_area=inlet_area)))


def probe(p,charge_s,release_s,tol,step,budget_s=90.,active_subspace=False):
    if any(not math.isfinite(v) or v<=0 for v in (charge_s,release_s)):raise ValueError('Positive finite declared durations required')
    began=time.perf_counter();gravity=np.zeros(4);initial=base.bank.initial(p,gravity);y=initial.copy()
    closed=base.closed.Closed(p);active=active_bank.Active(p) if active_subspace else None
    phases=[];samples=[];failure=None;last_call=None;calls=0
    for start,end,release,label in ((0.,charge_s,False,'charge'),(charge_s,charge_s+release_s,True,'release')):
        controls=tuple(base.bank.supply.gas.Control(release=release and i in p.active_calipers) for i in range(p.supply.count))
        reduced_law=active if release else closed
        lift=(lambda z:z) if reduced_law is None else reduced_law.expand
        reduced=y if reduced_law is None else reduced_law.compress(y)
        def rhs(t,z):
            nonlocal last_call,calls
            last_call=float(t);calls+=1
            if time.perf_counter()-began>budget_s:raise RuntimeError('Arming case budget')
            if reduced_law is None:return base.bank.evaluate(p,z,controls,50.,gravity)[0]
            return reduced_law.evaluate(z,controls,50.,gravity,'healthy')[0]
        def boundary(t,z):return min(base.bank.pressure_margins(p,lift(z)))
        boundary.terminal=True;boundary.direction=-1
        try:
            sol=solve_ivp(rhs,(start,end),reduced,method='Radau',rtol=tol,atol=tol*1e-3,max_step=step,
                jac=lambda t,z:base.jacobian(rhs,t,z,p,None if reduced_law is None else reduced_law.indices),events=boundary,dense_output=True)
            if not sol.success:raise RuntimeError(sol.message)
        except Exception as exc:return dict(error=repr(exc),completed_phases=phases,samples=samples,failed_phase=label,last_internal_call_s=last_call,rhs_calls=calls,elapsed_s=time.perf_counter()-began)
        times=np.unique(np.r_[sol.t,np.arange(start,sol.t[-1],.005),sol.t[-1]])
        for t,z in zip(times,sol.sol(times).T):
            full=lift(z);checks=ready(p,full)
            samples.append(dict(t=float(t),phase=label,gas_temperature_K=base.temperatures(p,full).tolist(),
                gauge_pressure_Pa=(p.maximum_gauge_pressure_Pa-base.bank.pressure_margins(p,full)).tolist(),ready=all(checks.values()),checks=checks))
        y=lift(sol.y[:,-1]);phases.append(dict(name=label,end=float(sol.t[-1]),state=y.tolist(),nfev=sol.nfev,njev=sol.njev))
        if len(sol.t_events[0]):failure='pressure';break
    pilot=[p.air_size+3*i+2 for i in range(p.supply.count)]
    release_rows=[r for r in samples if r['phase']=='release']
    ready_rows=[r for r in release_rows if r['ready']]
    late=[r for r in release_rows if r['t']>=charge_s+release_s-.5-1e-12]
    return dict(tolerance=tol,maximum_step_s=step,elapsed_s=time.perf_counter()-began,phases=phases,samples=samples,
        initial=initial.tolist(),final=y.tolist(),failure=failure,
        energy_error_J=base.bank.accounted(p,y,gravity)-base.bank.accounted(p,initial,gravity)-sum(y[pilot]-initial[pilot]),
        mass_error_kg=base.bank.mass_accounted(p,y)-base.bank.mass_accounted(p,initial),
        peak_sampled_gas_K=np.max([r['gas_temperature_K'] for r in samples],axis=0).tolist(),
        first_sampled_ready_s=ready_rows[0]['t'] if ready_rows else None,
        ready_through_last_half_second=bool(release_s>=.5 and late and all(r['ready'] for r in late)),
        final_readiness=ready(p,y))


def run(output,charge_s,release_s,inlet_area=1e-6,budget_s=90.,active_subspace=False):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);began=time.perf_counter()
    files=[__file__,active_bank.__file__,base.__file__,base.bank.__file__,base.bank.supply.__file__,base.bank.supply.gas.__file__,base.bank.valves.__file__,base.bank.relief_port.__file__,base.bank.wall_port.__file__,base.closed.__file__,base.symmetry.__file__,base.old_reference.__file__,artifact_json.__file__,'scripts/n10_viscous_restriction.py']
    manifest=lambda:{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files}
    if budget_s not in (90.,180.):raise ValueError('Declared bounded investigation budget required')
    sources=manifest();p=parameters(inlet_area)
    protocol=dict(scope=__doc__,charge_s=charge_s,release_s=release_s,parameters=asdict(p),sources=sources,active_subspace=active_subspace,
        budget_per_case_s=budget_s,tolerances=[1e-7,1e-8],maximum_steps_s=[.01,.005],energy_gate_J=1e-5,mass_gate_kg=1e-10,
        sampled_temperature_pair_K=.05,sampled_all_gas_screen_K=373.15,readiness_last_window_s=.5,
        uncertainty='Effective wall properties, chamber dead volume and restrictions are unmeasured hypotheses; caliper gas rating unknown.')
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');rows=[]
    for tol,step in zip(protocol['tolerances'],protocol['maximum_steps_s']):
        row=probe(p,charge_s,release_s,tol,step,budget_s,active_subspace);rows.append(row)
        (output/f'{tol:g}.json').write_text(artifact_json.dumps(row),encoding='utf-8')
        print({k:v for k,v in row.items() if k not in ('phases','samples','initial','final')},flush=True)
        if 'error' in row:break
    checks=base.compare(*rows) if len(rows)==2 and all('final' in r for r in rows) else dict(completed=False)
    result=dict(checks=checks,numerically_valid=all(checks.values()),sources_unchanged=sources==manifest(),elapsed_s=time.perf_counter()-began,
        release_ready=all(r.get('ready_through_last_half_second',False) for r in rows),
        sampled_all_gas_screen_pass=all(max(r.get('peak_sampled_gas_K',[float('inf')]))<=373.15 for r in rows),hardware_qualified=False)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--charge-s',type=float,required=True);p.add_argument('--release-s',type=float,required=True)
    p.add_argument('--inlet-area',type=float,default=1e-6);p.add_argument('--budget-s',type=float,choices=(90.,180.),default=90.)
    p.add_argument('--active-subspace',action='store_true')
    a=p.parse_args();run(a.output,a.charge_s,a.release_s,a.inlet_area,a.budget_s,a.active_subspace)
