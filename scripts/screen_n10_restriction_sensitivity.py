"""Declared gas/valve sensitivity screen, not a coupled mission or calibration."""
import argparse,hashlib,itertools,json,time
from dataclasses import replace
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from scripts import run_n10_service as service


def case(m,viscosity,length,coefficient,tolerance):
    p=replace(m.pneumatic.plant,flow_viscosity_Pa_s=viscosity,restriction_length_m=length,discharge_coefficient=coefficient)
    initial=np.r_[service.pneu.initial(p),0.,1.,0.];energy=service.pneu.accounted(p,initial[:10]);mass=sum(initial[[0,2,6]])
    required=1.1*(m.mechanical.hook_mass+m.mechanical.density/2)*9.81*service.d.ports.radius(m.mechanical,1.)
    intervals=[];state=initial;began=time.perf_counter()
    for release,duration in ((True,.2),(False,.3)):
        command=service.pneu.Control(release=release)
        def rhs(t,y):
            valve,info=service.d.valve_law.evaluate(m.valves,y[10:],command,50.)
            gas,_=service.pneu.evaluate(p,y[:10],command,flow_fractions=info['flow_fractions'])
            return np.r_[gas,valve]
        def threshold(t,y):
            if release:return y[4]-1e-5
            force=service.pneu.contacts(p,y[4],y[5])[0]
            return force*m.pneumatic.friction_coefficient*m.pneumatic.braking_radius_m-required
        threshold.direction=1;threshold.terminal=False
        solution=solve_ivp(rhs,(0.,duration),state,method='Radau',rtol=tolerance,atol=tolerance*1e-3,max_step=.002,events=threshold)
        if not solution.success:raise RuntimeError(solution.message)
        state=solution.y[:,-1]
        energy_error=max(abs(service.pneu.accounted(p,y[:10])-energy) for y in solution.y.T)
        mass_error=max(abs(sum(y[[0,2,6]])-mass) for y in solution.y.T)
        event=float(solution.t_events[0][0]) if len(solution.t_events[0]) else None
        intervals.append(dict(release=release,threshold_time_s=event,energy_error_J=float(energy_error),mass_error_kg=float(mass_error),steps=len(solution.t)-1))
    checks=dict(release_before_motion=intervals[0]['threshold_time_s'] is not None and intervals[0]['threshold_time_s']<.2,
        hold_before_unload=intervals[1]['threshold_time_s'] is not None and intervals[1]['threshold_time_s']<.2,
        energy=max(r['energy_error_J'] for r in intervals)<1e-5,mass=max(r['mass_error_kg'] for r in intervals)<1e-10)
    return dict(viscosity_Pa_s=viscosity,length_m=length,discharge_coefficient=coefficient,tolerance=tolerance,intervals=intervals,checks=checks,passed=all(checks.values()),elapsed_s=time.perf_counter()-began,final=state.tolist())


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);m,*_=service.fixture();sources={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};rows=[];began=time.perf_counter()
    for viscosity,length,coefficient in itertools.product((.925e-5,1.85e-5,3.7e-5),(.0001,.001,.01),(.5,.7,.9)):
        row=case(m,viscosity,length,coefficient,1e-8);rows.append(row)
        (output/f'case-{len(rows):02d}.json').write_text(json.dumps(row,indent=2,allow_nan=False),encoding='utf-8')
        print(dict(case=len(rows),passed=row['passed'],release_s=row['intervals'][0]['threshold_time_s'],return_s=row['intervals'][1]['threshold_time_s']),flush=True)
    worst=max(rows,key=lambda r:max(x['threshold_time_s'] or float('inf') for x in r['intervals']))
    refined=case(m,worst['viscosity_Pa_s'],worst['length_m'],worst['discharge_coefficient'],1e-9)
    times=[abs(x['threshold_time_s']-y['threshold_time_s']) if x['threshold_time_s'] is not None and y['threshold_time_s'] is not None else None for x,y in zip(worst['intervals'],refined['intervals'])]
    unchanged=sources=={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report=dict(passed=all(r['passed'] for r in (*rows,refined)) and all(t is not None and t<1e-4 for t in times) and unchanged,rows=rows,worst_refined=refined,threshold_refinement_error_s=times,source_manifest=sources,sources_unchanged=unchanged,elapsed_s=time.perf_counter()-began,
        scope='27 assumed restriction coordinates, fixed 50 V pilot source, finite shared gas/valve/piston states; no payload motion, battery depletion or measured valve fit. Only the slowest threshold case is time-refined.')
    (output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8');print(dict(passed=report['passed'],elapsed_s=report['elapsed_s'],threshold_refinement_error_s=times),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();run(args.output)
