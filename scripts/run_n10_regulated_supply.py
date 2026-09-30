"""Bounded supported supply cycles; pressure outcome separate from numerics.

Three release/apply cycles share all gas stores. Independent blocked exhaust
and regulator fail-open cases start from declared fresh states. No brake disc,
person, regulator hardware calibration or moving-flow qualification.
"""
import argparse,hashlib,json,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_regulated_supply as plant,artifact_json


def scales(p):return np.r_[[.1,10000.,.001,100.,1.],np.tile([.001,100.,.001,1.,.001,100.,100.,100.],p.count),100.]


def simulate(p,case,tol,deadline):
    initial=plant.initial(p);state=initial.copy();samples=[];intervals=[];terminal=None;begin=time.perf_counter()
    def observe(t,y,controls):
        _,meta=plant.evaluate(p,y,controls,'open' if case=='regulator-open' else 'healthy')
        return dict(time_s=float(t),state=y.tolist(),**meta)
    samples.append(observe(0.,initial,[plant.gas.Control(release=True,exhaust_blocked=case=='blocked-one' and i==0) for i in range(p.count)]))
    try:
        for cycle in range(3):
            for release,start,end in ((True,3.*cycle,3.*cycle+1.5),(False,3.*cycle+1.5,3.*cycle+3.)):
                controls=[plant.gas.Control(release=release,exhaust_blocked=case=='blocked-one' and i==0) for i in range(p.count)]
                def rhs(t,y):
                    if time.perf_counter()>deadline:raise RuntimeError('Regulated-supply review budget')
                    return plant.evaluate(p,y,controls,'open' if case=='regulator-open' else 'healthy')[0]
                def jac(t,y):
                    J=np.empty((len(y),len(y)))
                    for j,h in enumerate(1e-7*np.maximum(scales(p),abs(y))):
                        plus=y.copy();minus=y.copy();plus[j]+=h;minus[j]-=h;J[:,j]=(rhs(t,plus)-rhs(t,minus))/(2*h)
                    return J
                def pressure_limit(t,y):
                    return 100*6894.757293-max(plant.gas.gas(p.caliper,s)[2]-p.caliper.ambient_pressure for s in plant.chambers(p,y))
                pressure_limit.terminal=True;pressure_limit.direction=-1
                solution=solve_ivp(rhs,(start,end),state,method='Radau',rtol=tol,atol=tol*.01*scales(p),jac=jac,max_step=.01,dense_output=True,events=pressure_limit)
                if not solution.success:raise RuntimeError(solution.message)
                stop=float(solution.t[-1]);times=np.arange(round(start*100),round(end*100)+1)/100.;times=times[times<=stop+1e-12]
                if not len(times) or abs(times[-1]-stop)>1e-12:times=np.r_[times,stop]
                for t in times:
                    if samples and abs(samples[-1]['time_s']-t)<1e-12:continue
                    samples.append(observe(t,solution.sol(t),controls))
                state=solution.y[:,-1];intervals.append(dict(start_s=start,end_s=stop,release=release,nfev=solution.nfev,njev=solution.njev))
                if solution.t_events[0].size:terminal='catalogue-maximum-pressure';break
            if terminal:break
        failure=None
    except Exception as error:failure=repr(error)
    E0=plant.accounted(p,initial);M0=plant.mass_accounted(p,initial)
    energy=max((abs(plant.accounted(p,np.array(r['state']))-E0) for r in samples),default=float('inf'))
    mass=max((abs(plant.mass_accounted(p,np.array(r['state']))-M0) for r in samples),default=float('inf'))
    phases=[]
    for cycle in range(3):
        selected=[r for r in samples if 3*cycle+.9-1e-12<=r['time_s']<=3*cycle+1.5+1e-12]
        if selected:
            gauge=[c['chamber_pressure_Pa']-p.caliper.ambient_pressure for r in selected for c in r['calipers']]
            phases.append(dict(cycle=cycle+1,minimum_release_pressure_Pa=min(gauge),full_release_pressure_supported=min(gauge)>=85*6894.757293))
    result=dict(case=case,tolerance=tol,initial_state=initial.tolist(),final_state=state.tolist(),samples=samples,intervals=intervals,terminal=terminal,failure=failure,
        energy_error_J=energy,mass_error_kg=mass,energy_gate_J=1e-5,mass_gate_kg=1e-10,cycles=phases,wall_s=time.perf_counter()-begin)
    result['numerical_pass']=failure is None and energy<=1e-5 and mass<=1e-10
    result['normal_pressure_pass']=result['numerical_pass'] and terminal is None and len(phases)==3 and all(r['full_release_pressure_supported'] for r in phases)
    return result


def run(output):
    if output.exists():raise ValueError('Fresh supply reference required')
    output.mkdir();began=time.perf_counter();p=plant.Parameters();paths=[Path(x) for x in (__file__,plant.__file__,plant.gas.__file__)];paths.append(Path('scripts/n10_viscous_restriction.py'))
    sources={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths};result=dict(scope=__doc__,parameters=asdict(p),sources=sources,budget_s=1800,cases=[],passed=False)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        for case in ('healthy','blocked-one','regulator-open'):
            runs=[]
            for tol in (1e-7,1e-8):
                row=simulate(p,case,tol,began+1800);runs.append(row);(output/(case+'-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
                print({k:v for k,v in row.items() if k not in ('samples','initial_state','final_state','intervals')},flush=True)
                if not row['numerical_pass']:raise RuntimeError('Supply numerical gate failed')
            a,b=runs;rowsA={round(r['time_s'],10):r for r in a['samples']};rowsB={round(r['time_s'],10):r for r in b['samples']};times=sorted(set(rowsA)&set(rowsB))
            if not times:raise RuntimeError('Shared physical observation clocks required')
            state_error=np.max([abs(np.array(rowsA[t]['state'])-rowsB[t]['state']) for t in times],axis=0)
            limits=1e-4*scales(p);event_error=abs(a['samples'][-1]['time_s']-b['samples'][-1]['time_s'])
            pair=dict(case=case,numerical_pass=bool(np.all(state_error<=limits) and event_error<=1e-4 and a['terminal']==b['terminal']),state_errors=state_error.tolist(),state_limits=limits.tolist(),event_time_error_s=event_error,normal_pressure_pass=a['normal_pressure_pass'] and b['normal_pressure_pass'],terminal=b['terminal'],final_pad_force_N=[r['pad_force_N'] for r in b['samples'][-1]['calipers']])
            result['cases'].append(pair)
        result['passed']=all(c['numerical_pass'] for c in result['cases'])
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(f.read_bytes()).hexdigest()==sources[str(f)] for f in paths),elapsed_s=time.perf_counter()-began,hardware_qualified=False)
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','parameters')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
