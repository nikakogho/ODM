"""Regulator-fail-open relief sensitivity from a physically charged state.

At 1 s of the supported healthy reference, retain all stores/piston states,
then fail the regulator open while continuing release for 1 s. Relief is a
conditional first-order port; results are not a selected-product rating.
"""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_supply_relief as plant,run_n10_regulated_supply as reference,artifact_json


def simulate(p,initial,fault,tol,deadline):
    scale=np.r_[reference.scales(p.supply),1.,.001,100.];controls=[plant.supply.gas.Control(release=True)]*p.supply.count
    def rhs(t,y):
        if time.perf_counter()>deadline:raise RuntimeError('Relief sensitivity 900 s campaign budget')
        return plant.evaluate(p,y,controls,'open',fault)[0]
    def jac(t,y):
        J=np.empty((len(y),len(y)))
        for j,h in enumerate(1e-7*np.maximum(scale,abs(y))):
            a=y.copy();b=y.copy();a[j]+=h;b[j]-=h;J[:,j]=(rhs(t,a)-rhs(t,b))/(2*h)
        return J
    def maximum(t,y):
        states=plant.supply.chambers(p.supply,y[:-3]);g=p.supply.caliper
        return 100*6894.757293-max(plant.supply.gas.gas(g,s)[2]-g.ambient_pressure for s in states)
    maximum.terminal=True;maximum.direction=-1
    begin=time.perf_counter();sol=solve_ivp(rhs,(1.,2.),initial,method='Radau',rtol=tol,atol=tol*.01*scale,jac=jac,max_step=.002,dense_output=True,events=maximum)
    if not sol.success:raise RuntimeError(sol.message)
    stop=float(sol.t[-1]);times=np.r_[np.arange(1000,2001)/1000.];times=times[times<=stop+1e-12]
    if abs(times[-1]-stop)>1e-12:times=np.r_[times,stop]
    samples=[];energy=[];mass=[];E0=plant.accounted(p,initial);M0=plant.mass_accounted(p,initial)
    for t in times:
        y=sol.sol(t);_,meta=plant.evaluate(p,y,controls,'open',fault);samples.append(dict(time_s=float(t),state=y.tolist(),**meta));energy.append(abs(plant.accounted(p,y)-E0));mass.append(abs(plant.mass_accounted(p,y)-M0))
    # Include the integrator's accepted knots in conservation/pressure audit,
    # not just evenly spaced displayed samples.
    gauges=[]
    for y in np.c_[sol.y,np.array([r['state'] for r in samples]).T].T:
        energy.append(abs(plant.accounted(p,y)-E0));mass.append(abs(plant.mass_accounted(p,y)-M0))
        gauges.extend(plant.supply.gas.gas(p.supply.caliper,s)[2]-p.supply.caliper.ambient_pressure for s in plant.supply.chambers(p.supply,y[:-3]))
    terminated=bool(sol.t_events[0].size);numerical=max(energy)<=1e-5 and max(mass)<=1e-10
    return dict(tolerance=tol,samples=samples,energy_error_J=max(energy),mass_error_kg=max(mass),terminal='catalogue-pressure-limit' if terminated else None,
        numerical_pass=numerical,release_pressure_min_Pa=min(gauges),peak_pressure_Pa=max(gauges),pressure_envelope_pass=not terminated and min(gauges)>=85*6894.757293,
        wall_s=time.perf_counter()-begin,nfev=sol.nfev,njev=sol.njev)


def run(parent,output):
    if output.exists():raise ValueError('Fresh relief campaign required')
    output.mkdir();began=time.perf_counter();files=[parent/'protocol.json',parent/'summary.json',parent/'healthy-1e-08.json']
    protocol=json.loads(files[0].read_bytes());receipt=json.loads(files[1].read_bytes());healthy=json.loads(files[2].read_bytes())
    if not receipt['passed'] or not receipt['sources_unchanged'] or not healthy['normal_pressure_pass']:raise ValueError('Qualified healthy parent required')
    for p,h in protocol['sources'].items():
        if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h:raise ValueError('Changed regulated parent source: '+p)
    params=protocol['parameters'];params['caliper']=plant.supply.gas.Parameters(**params['caliper']);supply=plant.supply.Parameters(**params);base=plant.Parameters(supply=supply)
    seed=next(r for r in healthy['samples'] if r['time_s']==1.);initial=np.r_[seed['state'],0.,0.,0.]
    files.extend(Path(f) for f in (__file__,plant.__file__,plant.supply.__file__,plant.supply.gas.__file__,reference.__file__,'scripts/n10_viscous_restriction.py','scripts/artifact_json.py'))
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    cases=[('nominal',base,'healthy'),('slow',replace(base,time_constant_s=.02),'healthy'),('small',replace(base,area_m2=8e-6),'healthy'),('undersized',replace(base,area_m2=1e-6),'healthy'),('stuck-closed',base,'closed')]
    result=dict(scope=__doc__,sources=sources,budget_s=900,energy_gate_J=1e-5,mass_gate_kg=1e-10,scenarios=[dict(name=n,parameters=asdict(p),fault=f) for n,p,f in cases],cases=[],passed=False)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        for name,p,fault in cases:
            runs=[]
            for tol in (1e-7,1e-8):
                row=simulate(p,initial,fault,tol,began+900);runs.append(row);(output/(name+'-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
                print(dict(case=name,**{k:v for k,v in row.items() if k!='samples'}),flush=True)
                if not row['numerical_pass']:raise RuntimeError('Relief conservation gate failed')
            a,b=runs;aa={round(r['time_s'],10):r for r in a['samples']};bb={round(r['time_s'],10):r for r in b['samples']};shared=sorted(set(aa)&set(bb));errors=np.max([abs(np.array(aa[t]['state'])-bb[t]['state']) for t in shared],axis=0)
            limits=1e-4*np.r_[reference.scales(p.supply),1.,.001,100.];event_error=abs(a['samples'][-1]['time_s']-b['samples'][-1]['time_s'])
            result['cases'].append(dict(name=name,paired_numerical_pass=bool(np.all(errors<=limits) and event_error<=1e-4 and a['terminal']==b['terminal']),errors=errors.tolist(),limits=limits.tolist(),event_error_s=event_error,pressure_envelope_pass=a['pressure_envelope_pass'] and b['pressure_envelope_pass'],peak_pressure_Pa=b['peak_pressure_Pa'],terminal=b['terminal']))
        result['passed']=all(c['paired_numerical_pass'] for c in result['cases'])
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()),elapsed_s=time.perf_counter()-began,hardware_qualified=False)
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','scenarios')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.parent,a.output)['passed'] else 1)
