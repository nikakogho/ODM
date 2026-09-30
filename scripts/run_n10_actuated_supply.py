"""Supported air/valve/finite-battery cycles and delayed disconnection outcome.

No pressure relief, moving-flow mechanics or disc/person motion in this join.
The physical battery, manifold and each valve/caliper state continue through
commands; faults never reset their stored energy or opening fractions.
"""
import argparse,hashlib,inspect,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_actuated_supply as plant,run_n10_regulated_supply as reference,artifact_json


def scales(p):return np.r_[reference.scales(p.supply),np.tile([1.,1.,100.],p.supply.count),50.,50.,100.]


def simulate(p,case,tol,deadline):
    initial=plant.initial(p);state=initial.copy();samples=[];audits=[];energy=[];mass=[];begin=time.perf_counter();E0=plant.accounted(p,initial);M0=plant.mass_accounted(p,initial);scale=scales(p)
    phases=([(0.,1.,True,True),(1.,6.,True,False)] if case=='disconnect' else [(1.5*i,1.5*(i+1),i%2==0,True) for i in range(6)])
    for start,end,release,connected in phases:
        controls=[plant.supply.gas.Control(release=release,exhaust_blocked=case=='blocked-one' and i==0) for i in range(p.supply.count)]
        def rhs(t,y):
            if time.perf_counter()>deadline:raise RuntimeError('Actuated supply 900 s review budget')
            return plant.evaluate(p,y,controls,connected=connected)[0]
        def jac(t,y):
            J=np.empty((len(y),len(y)))
            for j,h in enumerate(1e-7*np.maximum(scale,abs(y))):
                a=y.copy();b=y.copy();a[j]+=h;b[j]-=h;J[:,j]=(rhs(t,a)-rhs(t,b))/(2*h)
            return J
        def pressure(t,y):return 100*6894.757293-max(c['chamber_pressure_Pa']-p.supply.caliper.ambient_pressure for c in plant.evaluate(p,y,controls,connected=connected)[1]['calipers'])
        def empty(t,y):return y[-2]-p.circuit.empty_voltage
        pressure.terminal=True;pressure.direction=-1;empty.terminal=True;empty.direction=-1
        sol=solve_ivp(rhs,(start,end),state,method='Radau',rtol=tol,atol=tol*.01*scale,jac=jac,max_step=.01,dense_output=True,events=(pressure,empty))
        if not sol.success or any(len(x) for x in sol.t_events):raise RuntimeError('Physical pressure/battery boundary or integration failure: '+sol.message)
        times=np.arange(round(start*100),round(end*100)+1)/100.
        for t in times:
            if samples and abs(samples[-1]['time_s']-t)<1e-12:continue
            y=sol.sol(t);_,meta=plant.evaluate(p,y,controls,connected=connected);samples.append(dict(time_s=float(t),state=y.tolist(),**meta))
        for y in sol.y.T:
            energy.append(abs(plant.accounted(p,y)-E0));mass.append(abs(plant.mass_accounted(p,y)-M0))
        state=sol.y[:,-1];audits.append(dict(start_s=start,end_s=end,release=release,battery_connected=connected,nfev=sol.nfev,njev=sol.njev))
    for r in samples:
        energy.append(abs(plant.accounted(p,r['state'])-E0));mass.append(abs(plant.mass_accounted(p,r['state'])-M0))
    phases=[]
    if case!='disconnect':
        for cycle in range(3):
            selected=[r for r in samples if 3*cycle+.9<=r['time_s']<=3*cycle+1.5]
            phases.append(min(c['chamber_pressure_Pa']-p.supply.caliper.ambient_pressure for r in selected for c in r['calipers']))
    pad=[c['pad_force_N'] for c in samples[-1]['calipers']]
    # Report delayed physical response, rather than calling loss-of-connection
    # an instantaneous loss of pilot power. Thresholds are diagnostic only.
    loss=None
    if case=='disconnect':
        after=[r for r in samples if r['time_s']>=1.]
        loss=dict(command_loss_time_s=1.,first_sample_bus_below_24V_s=next((r['time_s'] for r in after if r['bus_V']<24.),None),first_sample_all_pads_above_1kN_s=next((r['time_s'] for r in after if min(c['pad_force_N'] for c in r['calipers'])>1000.),None),final_bus_V=samples[-1]['bus_V'])
    return dict(case=case,tolerance=tol,samples=samples,audits=audits,energy_error_J=max(energy),mass_error_kg=max(mass),numerical_pass=max(energy)<=1e-5 and max(mass)<=1e-10,release_minima_Pa=phases,release_pressure_pass=bool(phases) and all(x>=85*6894.757293 for x in phases),final_pad_forces_N=pad,disconnection=loss,wall_s=time.perf_counter()-begin)


def run(output):
    if output.exists():raise ValueError('Fresh finite-bus air join required')
    output.mkdir();began=time.perf_counter();p=plant.Parameters();paths=[Path(x) for x in (__file__,plant.__file__,plant.supply.__file__,plant.supply.gas.__file__,plant.valves.__file__,reference.__file__,inspect.getfile(type(p.circuit)),'scripts/n10_viscous_restriction.py','scripts/artifact_json.py',plant.electric.__file__,inspect.getfile(plant.reference))]
    sources={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths};result=dict(scope=__doc__,sources=sources,parameters=asdict(p),energy_gate_J=1e-5,mass_gate_kg=1e-10,budget_s=900,cases=[],passed=False)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        for case in ('healthy','blocked-one','disconnect'):
            runs=[]
            for tol in (1e-7,1e-8):
                row=simulate(p,case,tol,began+900);runs.append(row);(output/(case+'-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8');print({k:v for k,v in row.items() if k not in ('samples','audits')},flush=True)
                if not row['numerical_pass']:raise RuntimeError('Actuated supply conservation failure')
            a,b=runs
            if [r['time_s'] for r in a['samples']]!=[r['time_s'] for r in b['samples']]:raise ValueError('Same physical comparison clocks required')
            errors=np.max([abs(np.array(x['state'])-y['state']) for x,y in zip(a['samples'],b['samples'])],axis=0);limits=1e-4*scales(p)
            result['cases'].append(dict(case=case,paired_numerical_pass=bool(np.all(errors<=limits)),errors=errors.tolist(),limits=limits.tolist(),release_pressure_pass=a['release_pressure_pass'] and b['release_pressure_pass'],final_pad_forces_N=b['final_pad_forces_N'],disconnection=b['disconnection']))
        result['passed']=all(c['paired_numerical_pass'] for c in result['cases'])
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(f.read_bytes()).hexdigest()==sources[str(f)] for f in paths),elapsed_s=time.perf_counter()-began,hardware_qualified=False)
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','parameters')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
