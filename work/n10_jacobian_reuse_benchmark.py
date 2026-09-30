"""Bounded unchanged-law Radau warm-start comparison; no mission credit."""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scripts import artifact_json
from work import n10_fixed_bank_benchmark as data,n10_jacobian_reuse as reuse

core=data.cycle.core


def path(m,env,start,cp,warm,deadline):
    cache=reuse.Cache();real_solver=core.stiff.solve_ivp;state=start;rows=[];samples=[asdict(start.drive)];began=time.perf_counter()
    scope=None
    def solver(fun,span,y,**kwargs):
        return cache.solve(real_solver,scope,fun,span,y,**kwargs) if warm else real_solver(fun,span,y,**kwargs)
    fixed=tuple(cp['fixed']);schedule=cp['runtime']['payload']['schedule'][0];caps=(schedule['clutch_capacity'],None)
    with patch.object(core.stiff,'solve_ivp',solver):
        end_time=start.drive.time+.1
        while state.drive.time<end_time-1e-12:
            if time.perf_counter()>deadline:raise RuntimeError('Declared comparison wall budget')
            # A new mode/command topology never inherits an old Newton matrix.
            scope=(state.modes,state.drive.isolated,tuple(str(c) for c in state.drive.bank_controls),state.drive.bank_regulator_fault,state.drive.bank_relief_fault,caps)
            before=state.drive.time
            state,info=core.stiff.advance(m,env,state,min(.01,end_time-before),fixed=fixed,request=schedule['request'],
                clutch_capacity=caps[0],brake_capacity=None,isolated=state.drive.isolated,tolerance=1e-7,maximum_step=.001,mechanical_jacobian='fixed-bank')
            row=dict(time_s=state.drive.time,interval=info);rows.append(row)
            if info['event']:
                if not info['event'].startswith(('clutch_','brake_')):raise RuntimeError('Unexpected domain/electrical event '+info['event'])
                state,join=core.events.transition(m,env,state,info['event'],caps=caps,fixed=fixed,request=schedule['request'],isolated=state.drive.isolated,bracket_s=1e-8)
                row['join']=join
            samples.append(asdict(state.drive))
            if state.drive.time<=before or len(rows)>50:raise RuntimeError('Diagnostic clock progress required')
    return dict(end=asdict(state),rows=rows,samples=samples,cache=cache.counts(),elapsed_s=time.perf_counter()-began)


def run(output,input_path):
    if output.exists():raise ValueError('Fresh comparison required')
    output.mkdir(parents=True);began=time.perf_counter()
    files=(Path(__file__),Path(data.__file__),Path(reuse.__file__),input_path)
    def manifest():return {**data.cycle.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    before=manifest();protocol=dict(scope=__doc__,source_manifest=before,duration_s=.1,interval_s=.01,tolerance=1e-7,maximum_step_s=.001,
        wall_budget_s=900.,cases=['held_releasing','synthetic_released_moving'],methods=['fresh','warm'],
        gates=dict(q=1e-8,v=1e-7,circuit=1e-6,bank_state=1e-6,thermal_energy=1e-6,thermal_export=1e-6,event_clock_s=1e-8,energy_J=1e-6,mass_kg=1e-10))
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');cases=[];failure=None
    try:
        m,env,state,cp=data.imported(input_path)
        for moving in (False,True):
            start=data.released_motion(m,state) if moving else state
            start=replace(start,drive=data.cycle.actuation.release(m,start.drive,True))
            case=dict(name=protocol['cases'][int(moving)],initial=asdict(start),runs=[]);cases.append(case)
            for warm in (False,True):
                r=path(m,env,start,cp,warm,began+900);r['method']='warm' if warm else 'fresh';case['runs'].append(r)
                (output/f"{case['name']}-{r['method']}.json").write_text(artifact_json.dumps(r),encoding='utf-8')
                print(dict(case=case['name'],method=r['method'],elapsed_s=r['elapsed_s'],cache=r['cache']),flush=True)
            a,b=case['runs'];checks={};errors={}
            for key in ('q','v','circuit','bank_state','thermal_energy','thermal_export'):
                errors[key]=float(np.max(abs(np.asarray(a['end']['drive'][key])-b['end']['drive'][key]),initial=0.));checks[key]=errors[key]<=protocol['gates'][key]
            checks['clock']=abs(a['end']['drive']['time']-b['end']['drive']['time'])<=1e-8
            checks['modes']=a['end']['modes']==b['end']['modes']
            ea=[r for r in a['rows'] if r['interval']['event']];eb=[r for r in b['rows'] if r['interval']['event']]
            checks['events']=len(ea)==len(eb) and all(x['interval']['event']==y['interval']['event'] and abs(x['time_s']-y['time_s'])<=1e-8 for x,y in zip(ea,eb))
            checks['energy']=max(abs(r['interval']['energy_error_J']) for run in (a,b) for r in run['rows'])<=1e-6
            checks['mass']=max(r['interval']['pneumatic_mass_error_kg'] for run in (a,b) for r in run['rows'])<=1e-10
            checks['used_reuse']=b['cache']['reused']>0
            case.update(checks=checks,errors=errors,passed=all(checks.values()))
            print(dict(case=case['name'],checks=checks,errors=errors),flush=True)
    except Exception as error:failure=repr(error)
    result=dict(protocol=protocol,cases=cases,failure=failure,elapsed_s=time.perf_counter()-began,sources_unchanged=manifest()==before)
    result['passed']=failure is None and len(cases)==2 and all(c.get('passed',False) for c in cases) and result['sources_unchanged']
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('protocol','cases')},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.output,a.input)
