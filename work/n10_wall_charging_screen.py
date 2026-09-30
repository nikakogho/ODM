"""Prospective finite-wall/charging-flow screen, not a vessel qualification.

One bank, constant supported housing and 50 V external bus. No mechanical
payload, no free-body gas momentum. Fixed initial state, no store resets.
Changing regulator_area also bounds failed-open area: it represents a
permanent series restriction, not an optimistic fault-only controller.
"""
import argparse,hashlib,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_caliper_bank as bank,artifact_json,run_n10_regulated_supply as old_reference
from work import n10_symmetric_bank as symmetry
from work import n10_closed_bank as closed


CASES=[dict(name='adiabatic_fast',area=4e-6,G=0.,fraction=1.),
       dict(name='weak_fast',area=4e-6,G=.05,fraction=.1),
       dict(name='medium_fast',area=4e-6,G=.5,fraction=1.),
       dict(name='strong_fast',area=4e-6,G=5.,fraction=1.),
       dict(name='weak_throttled',area=4e-7,G=.05,fraction=.1),
       dict(name='medium_throttled',area=4e-7,G=.5,fraction=.1),
       dict(name='strong_throttled',area=4e-7,G=5.,fraction=.1)]


def parameters(case):
    p=bank.Parameters(friction_coefficient=.35,relief=bank.relief_port.Parameters())
    w=bank.wall_port.Parameters(capacity_J_K=(3.581*400*case['fraction'],.543*400*case['fraction']),gas_conductance_W_K=(case['G'],case['G']),ambient_conductance_W_K=(0.,0.))
    return replace(p,supply=replace(p.supply,regulator_area=case['area'],caliper=replace(p.supply.caliper,reservoir_volume=.0004)),walls=w)


def temperatures(p,y):
    g=p.supply.caliper
    return np.r_[y[1]/(y[0]*g.cv),y[3]/(y[2]*g.cv),[y[6+8*i]/(y[5+8*i]*g.cv) for i in range(4)]]


def scales(p):
    return np.r_[old_reference.scales(p.supply),np.tile([1.,1.,100.],p.supply.count),[1.,.001,100.] if p.relief is not None else [],[100.,100.,100.] if p.walls is not None else []]


def jacobian(rhs,t,y,p,indices=None):
    J=np.empty((len(y),len(y)))
    scale=scales(p) if indices is None else scales(p)[indices]
    for j,step in enumerate(1e-7*np.maximum(scale,abs(y))):
        plus=y.copy();minus=y.copy();plus[j]+=step;minus[j]-=step
        J[:,j]=(rhs(t,plus)-rhs(t,minus))/(2*step)
    return J


def probe(p,tol,maximum_step,budget_s=90.,symmetric=False,charging_only=False,closed_equilibrium=False):
    if closed_equilibrium and (not charging_only or symmetric):raise ValueError('Closed equilibrium is a separate charging-only reduction')
    began=time.perf_counter();gravity=np.zeros(4);y=bank.initial(p,gravity);initial=y.copy();phases=[];samples=[];failure=None;release_min=float('inf')
    def event(t,z):return min(bank.pressure_margins(p,z))
    event.terminal=True;event.direction=-1
    stationary=closed.Closed(p) if closed_equilibrium else None
    lift=stationary.expand if stationary is not None else ((lambda z:symmetry.expand(p,z)) if symmetric else (lambda z:z))
    reduce=stationary.compress if stationary is not None else ((lambda y:symmetry.compress(p,y)) if symmetric else (lambda y:y))
    keep=stationary.indices if stationary is not None else (symmetry.indices(p) if symmetric else None)
    plan=((0.,1.,False,'healthy','charge'),(1.,1.1,False,'open','regulator_failure')) if charging_only else ((0.,1.,False,'healthy','charge'),(1.,2.5,True,'healthy','release'),(2.5,3.5,False,'healthy','apply'),(3.5,3.6,False,'open','regulator_failure'))
    for start,end,release,fault,label in plan:
        controls=(bank.supply.gas.Control(release=release),)*4
        def rhs(t,z):
            if time.perf_counter()-began>budget_s:raise RuntimeError('Case runtime budget')
            if stationary is not None:return stationary.evaluate(z,controls,50.,gravity,fault)[0]
            return (symmetry.evaluate if symmetric else bank.evaluate)(p,z,controls,50.,gravity,fault)[0]
        pressure_event=lambda t,z:event(t,lift(z))
        pressure_event.terminal=True;pressure_event.direction=-1
        try:
            sol=solve_ivp(rhs,(start,end),reduce(y),method='Radau',rtol=tol,atol=tol*1e-3,jac=lambda t,z:jacobian(rhs,t,z,p,keep),max_step=maximum_step,events=pressure_event,dense_output=True)
        except Exception as exc:
            return dict(error=repr(exc),completed_phases=phases,samples=samples,elapsed_s=time.perf_counter()-began,failed_phase=label)
        if not sol.success:raise RuntimeError(sol.message)
        # Accepted knots plus regular observations. Maxima are explicitly
        # sampled, not claimed to be analytic continuum extrema.
        times=np.unique(np.r_[sol.t,np.arange(start,float(sol.t[-1]),.005),sol.t[-1]])
        values=np.array([lift(z) for z in sol.sol(times).T])
        for t,z in zip(times,values):
            gas=temperatures(p,z);wall=p.supply.caliper.ambient_temperature+z[p.wall_start:p.wall_start+2]/p.walls.capacity_J_K
            pressures=p.maximum_gauge_pressure_Pa-bank.pressure_margins(p,z)
            samples.append(dict(t=float(t),phase=label,gas_temperature_K=gas.tolist(),wall_temperature_K=wall.tolist(),gauge_pressure_Pa=pressures.tolist(),brake_capacity_Nm=bank.capacity(p,z)))
            if 2.<=t<=2.5 and label=='release':release_min=min(release_min,min(pressures[1:]))
        y=lift(sol.y[:,-1]);phases.append(dict(name=label,end=float(sol.t[-1]),state=y.tolist(),nfev=sol.nfev,njev=sol.njev))
        if len(sol.t_events[0]):failure='pressure';break
    pilots=[p.air_size+3*i+2 for i in range(4)]
    energy=bank.accounted(p,y,gravity)-bank.accounted(p,initial,gravity)-sum(y[pilots]-initial[pilots])
    return dict(tolerance=tol,maximum_step_s=maximum_step,elapsed_s=time.perf_counter()-began,phases=phases,samples=samples,final=y.tolist(),failure=failure,energy_error_J=energy,mass_error_kg=bank.mass_accounted(p,y)-bank.mass_accounted(p,initial),peak_sampled_gas_K=np.max([r['gas_temperature_K'] for r in samples],axis=0).tolist(),minimum_late_release_gauge_Pa=release_min if np.isfinite(release_min) else None)


def compare(a,b):
    if len(a['phases'])!=len(b['phases']):return dict(phases=False)
    # Distinct physical units, not one tolerance for every gas/thermal state.
    checks=dict(outcome=a['failure']==b['failure'],energy=max(abs(a['energy_error_J']),abs(b['energy_error_J']))<=1e-5,mass=max(abs(a['mass_error_kg']),abs(b['mass_error_kg']))<=1e-10,
        temperature=max(abs(np.array(a['peak_sampled_gas_K'])-b['peak_sampled_gas_K']))<=.05)
    for i,(pa,pb) in enumerate(zip(a['phases'],b['phases'])):
        checks[f'clock_{i}']=abs(pa['end']-pb['end'])<=1e-5
        p=parameters(CASES[0]);err=abs(np.array(pa['state'])-pb['state']);bounds=np.full(p.size,.01)
        bounds[[0,2]+[j for k in range(4) for j in (5+8*k,9+8*k)]+[p.valve_end+1]]=1e-7
        bounds[[7+8*k for k in range(4)]]=1e-6;bounds[[8+8*k for k in range(4)]]=1e-4
        bounds[[4,p.valve_end]+[j for k in range(4) for j in (p.air_size+3*k,p.air_size+3*k+1)]]=1e-4
        checks[f'state_{i}']=bool(np.all(err<=bounds))
    return checks


def run(output,symmetric=False,selected=None,charging_only=False,closed_equilibrium=False):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);began=time.perf_counter()
    files=[__file__,bank.__file__,bank.supply.__file__,bank.supply.gas.__file__,bank.valves.__file__,bank.relief_port.__file__,bank.wall_port.__file__,artifact_json.__file__,old_reference.__file__,symmetry.__file__,closed.__file__,'scripts/n10_viscous_restriction.py']
    sources={str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files}
    cases=CASES if selected is None else [case for case in CASES if case['name'] in selected]
    if selected is not None and (not selected or len(set(selected))!=len(selected) or {case['name'] for case in cases}!=set(selected)):raise ValueError('Explicit unique known case selection required')
    protocol=dict(scope=__doc__,cases=cases,symmetric=symmetric,charging_only=charging_only,closed_equilibrium=closed_equilibrium,tolerances=[1e-7,1e-8],maximum_steps_s=[.01,.005],case_budget_s=90.,campaign_budget_s=900.,sources=sources,
        temperature_limit_K=373.15,minimum_late_release_gauge_Pa=85*6894.757293,energy_gate_J=1e-5,mass_gate_kg=1e-10,peak_sampled_temperature_pair_K=.05,
        thermal_basis='Provisional effective wall fraction 0.1 or 1, nominal dry masses times assumed 400 J/kg/K; G values are explicit hypotheses, not measured convection. Ambient wall cooling zero.')
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');results=[]
    aborted=False
    for case in cases:
        rows=[];p=parameters(case)
        for tol,step in zip(protocol['tolerances'],protocol['maximum_steps_s']):
            if time.perf_counter()-began>900:raise RuntimeError('Campaign budget')
            try:row=probe(p,tol,step,symmetric=symmetric,charging_only=charging_only,closed_equilibrium=closed_equilibrium)
            except Exception as exc:row=dict(error=repr(exc))
            (output/f'{case["name"]}-{tol:g}.json').write_text(artifact_json.dumps(dict(parameters=asdict(p),**row)),encoding='utf-8');rows.append(row)
            if 'error' in row:
                aborted=True;break
        checks=compare(*rows) if len(rows)==2 and all('final' in row for row in rows) else dict(completed=False)
        numerical=all(checks.values());thermal=all(max(row.get('peak_sampled_gas_K',[float('inf')]))<=373.15 for row in rows)
        pressure=all(row.get('failure') is None and 'final' in row for row in rows)
        release=all(row.get('minimum_late_release_gauge_Pa') is not None and row['minimum_late_release_gauge_Pa']>=p.minimum_release_gauge_pressure_Pa for row in rows)
        result=dict(case=case,checks=checks,numerically_valid=numerical,sampled_thermal_screen_pass=thermal,pressure_survived=pressure,release_exercised=not charging_only,release_pressure_screen_pass=release,hardware_qualified=False)
        results.append(result);print(result,flush=True)
        if aborted:break
    final=dict(results=results,aborted=aborted,completed_case_count=len(results) if not aborted else len(results)-1,elapsed_s=time.perf_counter()-began,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()),scope=__doc__)
    (output/'summary.json').write_text(artifact_json.dumps(final),encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--symmetric',action='store_true');parser.add_argument('--cases',nargs='+');parser.add_argument('--charging-only',action='store_true');parser.add_argument('--closed-equilibrium',action='store_true');args=parser.parse_args();run(args.output,args.symmetric,args.cases,args.charging_only,args.closed_equilibrium)
