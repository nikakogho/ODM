"""Same-command 10/50 ms interval comparison during inactive-integral arming.

Imports preloaded physical state as new diagnostic data, not a historical
cross-source continuation. All 10 ms observations and controller ticks remain.
"""
import argparse,hashlib,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import continue_n10_service_cycle as cycle,artifact_json
from work import n10_fixed_bank_benchmark as benchmark


def probe(m,env,initial,cp,batch,tolerance=1e-7):
    if tolerance not in (1e-7,1e-8,1e-9):raise ValueError('Declared paired diagnostic tolerance required')
    began=time.perf_counter();profile=cycle.absolute.Schedule(**cp['profile']);p=cycle.pi.Parameters(**cp['controller_parameters']);memory=cycle.pi.Memory(**cp['controller_memory']);index=cp['controller_sample_index']
    state=replace(initial,drive=cycle.actuation.release(m,initial.drive,True));start=state.drive.time;end=start+.05;fixed=tuple(cp['fixed'])
    observations=[];ticks=[];intervals=[];samples=[];energy=cycle.core.h.accounted(m,state)+env.potential(state.drive.q)
    grid=start+np.arange(1,6)*.01
    def command(s):return cycle.pi.command(p,memory,profile,s,length=cp['length'],travel=cp['travel_m'],mass=m.mechanical.hook_mass+m.mechanical.density/2,
        motion_authorized=False,acceleration_mass=cp['controller_acceleration_mass_kg'])
    def record(s):
        observations.append(dict(time_s=s.drive.time,paid_length_m=s.drive.q[6]));samples.append(asdict(s))
    while state.drive.time<end-1e-12:
        if time.perf_counter()-began>180:raise RuntimeError('Batch pair case budget')
        memory,index,new=cycle.inactive_sampling.ticks(p,memory,index,profile,state.drive.time,state.drive.q[6],observations,length=cp['length'],travel=cp['travel_m'],motion=False)
        ticks.extend(asdict(r) for r in new)
        now=state.drive.time;stop=min(now+batch,end)
        times=grid[(grid>now+1e-12)&(grid<=stop+1e-12)]
        state,row=cycle.core.stiff.advance(m,env,state,stop-now,fixed=fixed,command=command,clutch_capacity=120.,brake_capacity=None,
            isolated=False,tolerance=tolerance,maximum_step=.001,mechanical_jacobian='fixed-bank',sample_times=np.clip(times-now,0.,stop-now),on_sample=record)
        intervals.append(row)
        if row['event'] is not None or not row['completed_interval']:raise RuntimeError('Unexpected event: retain failure; no unowned transition')
    memory,index,new=cycle.inactive_sampling.ticks(p,memory,index,profile,state.drive.time,state.drive.q[6],observations,length=cp['length'],travel=cp['travel_m'],motion=False)
    ticks.extend(asdict(r) for r in new)
    return dict(batch_s=batch,tolerance=tolerance,initial=asdict(initial),end=asdict(state),samples=samples,observations=observations,controller_samples=ticks,memory=asdict(memory),index=index,
        intervals=intervals,elapsed_s=time.perf_counter()-began,energy_error_J=cycle.core.h.accounted(m,state)+env.potential(state.drive.q)-energy)


def run(output,input_path,tolerance=1e-7):
    if tolerance not in (1e-7,1e-8,1e-9):raise ValueError('Declared paired diagnostic tolerance required')
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);began=time.perf_counter()
    def manifest():return {**cycle.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,benchmark.__file__)}}
    sources=manifest();protocol=dict(scope=__doc__,sources=sources,input_sha256=hashlib.sha256(input_path.read_bytes()).hexdigest(),input=str(input_path),
        batches_s=[.01,.05],duration_s=.05,tolerance=tolerance,maximum_step_s=.001,case_budget_s=180.,gates=dict(q=1e-8,v=1e-7,circuit=1e-5,bank_state=1e-5,thermal_energy=1e-5,thermal_export=1e-5,memory_error_m=1e-8,energy_J=1e-6))
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    m,env,state,cp=benchmark.imported(input_path);rows=[]
    for batch in protocol['batches_s']:
        try:row=probe(m,env,state,cp,batch,tolerance)
        except Exception as exc:row=dict(error=repr(exc),batch_s=batch)
        rows.append(row);(output/f'{batch:g}.json').write_text(artifact_json.dumps(row),encoding='utf-8')
        print(dict(batch_s=batch,elapsed_s=row.get('elapsed_s'),error=row.get('error')),flush=True)
        if 'error' in row:break
    checks=dict(completed=len(rows)==2 and all('end' in r for r in rows));errors={}
    if checks['completed']:
        a,b=rows
        checks['initial']=a['initial']==b['initial'];checks['clock']=abs(a['end']['drive']['time']-b['end']['drive']['time'])<=1e-12
        checks['grid']=len(a['samples'])==len(b['samples'])==5 and all(abs(x['drive']['time']-y['drive']['time'])<=1e-12 for x,y in zip(a['samples'],b['samples']))
        for key in ('q','v','circuit','bank_state','thermal_energy','thermal_export'):
            errors[key]=float(max(np.max(abs(np.array(x['drive'][key])-y['drive'][key]),initial=0.) for x,y in zip(a['samples']+[a['end']],b['samples']+[b['end']])))
            checks[key]=errors[key]<=protocol['gates'][key]
        checks['memory_ticks']=len(a['controller_samples'])==len(b['controller_samples'])==5 and all(abs(x['time_s']-y['time_s'])<=1e-12 and abs(x['error_m']-y['error_m'])<=1e-8 and x['integral_N']==y['integral_N'] for x,y in zip(a['controller_samples'],b['controller_samples']))
        checks['energy']=max(abs(r['energy_error_J']) for r in rows)<=1e-6
        checks['mass']=max(v['pneumatic_mass_error_kg'] for r in rows for v in r['intervals'])<=1e-10
    checks['sources_unchanged']=sources==manifest()
    result=dict(passed=all(checks.values()),checks=checks,errors=errors,elapsed_s=time.perf_counter()-began,scope=__doc__)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('input',type=Path);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8,1e-9),default=1e-7);a=p.parse_args();run(a.output,a.input,a.tolerance)
