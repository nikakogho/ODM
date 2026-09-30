"""Same-current-source interval comparison from explicitly imported test data.

Not a cross-source restart or continuation of a qualified mission. Historical
parameter/state data is copied exactly, checked for integrity, and both methods
start a NEW diagnostic. No historical acceptance/source check is overwritten.
"""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import continue_n10_service_cycle as cycle,artifact_json


def imported(path):
    cp=json.loads(path.read_bytes());r=cycle.core.restart;envelope=cp['runtime'];p=envelope['payload']
    if r.digest(p)!=envelope['sha256']:raise ValueError('Input integrity mismatch')
    d=r.d;e=r.e
    m=r.restore(d.Model(r.w.Model(),d.electrical.from_inputs(r.reference())),p['model'])
    env=e.Environment(m.mechanical,tuple(r.restore(e.Spring(e.Point('upper'),e.Point('hook'),0.,0.),v) for v in p['springs']),
        r.restore(e.dissipation.Parameters(),p['dissipation']),r.restore(e.bending.Parameters(),p['bending']),r.restore(e.self_contact.Parameters(),p['self_contact']))
    raw=p['state'];s=r.restore(d.initial(m),raw['drive']);d.validate(m,s)
    events=tuple({**v,'before':tuple(v['before']),'after':tuple(v['after'])} for v in raw['events'])
    state=r.h.State(s,tuple(raw['modes']),raw['projection_work'],events)
    if r.canonical(asdict(m))!=r.canonical(p['model']) or r.canonical(asdict(state))!=r.canonical(raw):raise ValueError('Exact initial-data copy required')
    if m.caliper_bank is None or m.pneumatic_mount is not None:raise ValueError('Supported finite bank required')
    return m,env,state,cp


def released_motion(m,state):
    """Declared synthetic moving initial datum, not a completed release path."""
    d=cycle.core.d;p=m.caliper_bank;g=p.supply.caliper;y=np.array(state.drive.bank_state);x=.0018
    pressure=g.ambient_pressure+(g.spring_preload+g.spring_stiffness*x)/g.piston_area
    volume=g.dead_volume+g.piston_area*x
    for i in p.active_calipers:
        y[5+8*i]=pressure*volume/(g.gas_constant*g.ambient_temperature)
        y[6+8*i]=pressure*volume/(g.gamma-1);y[7+8*i]=x;y[8+8*i]=0.
        y[p.air_size+3*i:p.air_size+3*i+2]=[1.,0.]
    v=list(state.drive.v);v[6]=v[7]=.1
    radius=d.w.winding_radius(m.mechanical,state.drive.q[6]);v[-1]=.1/radius;v[-2]=m.electrical.gear.ratio*v[-1]
    s=replace(state.drive,v=tuple(map(float,v)),bank_state=tuple(map(float,y)),mode='clutch')
    result=cycle.core.h.State(s,(0,2));d.validate(m,s)
    if not cycle.core.guards.release_ready(m,result)['passed']:raise ValueError('Synthetic released datum must meet the actual release guard')
    return result


def run(output,inputs,moving=False):
    if output.exists():raise ValueError('Fresh comparison required')
    output.mkdir(parents=True);began=time.perf_counter()
    def manifest():return {**cycle.sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    sources=manifest();protocol=dict(scope=__doc__,sources=sources,inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        methods=['finite','fixed-bank'],tolerance=1e-7,maximum_step_s=.001,duration_s=.01,investigation_budget_s=600.,
        synthetic_released_motion=moving,gates=dict(event_clock_s=1e-8,position=1e-8,velocity=1e-7,electrical=1e-6,bank=1e-6,thermal=1e-6,energy_J=1e-6,mass_kg=1e-10))
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');cases=[]
    for path in inputs:
        if time.perf_counter()-began>600:break
        m,env,state,cp=imported(path);fixed=tuple(cp['fixed']);schedule=cp['runtime']['payload']['schedule'][0]
        if moving:state=released_motion(m,state)
        request=schedule['request'];capacity=schedule['clutch_capacity'];isolated=state.drive.isolated
        started=time.perf_counter()
        y,rhs,_=cycle.core.d.interval(m,state.drive,request=request,clutch_capacity=capacity,brake_capacity=None,isolated=isolated,fixed=fixed,environment=env,_event_probe=True)
        rhs(y);prepare=time.perf_counter()-started;rows=[]
        for method in protocol['methods']:
            started=time.perf_counter()
            try:
                end,info=cycle.core.stiff.advance(m,env,state,.01,fixed=fixed,request=request,clutch_capacity=capacity,brake_capacity=None,isolated=isolated,
                    tolerance=1e-7,maximum_step=.001,mechanical_jacobian=method)
                row=dict(method=method,end=asdict(end),interval=info,elapsed_s=time.perf_counter()-started)
            except Exception as exc:row=dict(method=method,error=repr(exc),elapsed_s=time.perf_counter()-started)
            rows.append(row);print(dict(input=str(path),method=method,elapsed_s=row['elapsed_s'],error=row.get('error')),flush=True)
        checks=dict(completed=all('end' in r for r in rows));errors={}
        if checks['completed']:
            a,b=rows;sa,sb=[r['end']['drive'] for r in rows]
            checks['event']=a['interval']['event']==b['interval']['event']
            checks['clock']=abs(sa['time']-sb['time'])<=1e-8
            checks['modes']=a['end']['modes']==b['end']['modes']
            for key,limit in (('q',1e-8),('v',1e-7),('circuit',1e-6),('bank_state',1e-6),('thermal_energy',1e-6),('thermal_export',1e-6)):
                errors[key]=float(np.max(abs(np.array(sa[key])-sb[key]),initial=0.));checks[key]=errors[key]<=limit
            checks['energy']=max(abs(r['interval']['energy_error_J']) for r in rows)<=1e-6
            checks['mass']=max(r['interval']['pneumatic_mass_error_kg'] for r in rows)<=1e-10
            checks['methods_reported']=[r['interval']['mechanical_jacobian'] for r in rows]==protocol['methods']
        case=dict(input=str(path),synthetic_released_motion=moving,initial=asdict(state),preparation_s=prepare,rows=rows,checks=checks,errors=errors,passed=all(checks.values()))
        cases.append(case);(output/f'{len(cases)}.json').write_text(artifact_json.dumps(case),encoding='utf-8')
    result=dict(cases=cases,elapsed_s=time.perf_counter()-began,sources_unchanged=sources==manifest(),complete=len(cases)==len(inputs))
    result['passed']=result['complete'] and result['sources_unchanged'] and all(c['passed'] for c in cases)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='cases'},flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('inputs',type=Path,nargs='+');p.add_argument('--released-motion',action='store_true');a=p.parse_args();run(a.output,a.inputs,a.released_motion)
