"""Complete 810 kN disturbance, capacity release, slip and recapture comparison.

The saved original initial state already includes the declared impulse. Both
runs start there; no prefix, energy or state reset at capacity. Exact held
response is opt-in and is never applied to paying material. Same moving RHS,
finite derivative, capacity/zero-slip events and independent heat quadrature.
"""
from dataclasses import asdict,replace
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
from scripts import artifact_json,n05_stiff_interval as stiff,n09_held_response as held
from scripts import n09_capacity_release as release,n09_zero_slip_join as zero
from work import n09_branch_matrix_probe as loader,n09_direct_probe as probe,n09_routed_retrieval_campaign as observe


def sources():
    paths=[Path(x.__file__).resolve() for x in (held,release,zero,loader)] + [Path(__file__).resolve()]
    return {**probe.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def run(old,m,e,start,fixed,tolerance,output,origin_sources):
    a=loader.cp.a;mm=m.mechanical;s=start;base=a.energy(m,e,s);began=time.perf_counter()
    rows=[];samples=[];states=[asdict(s)];events=[];pending=None;failure=None;peaks={};slack=False
    advance=observe.observer(stiff.advance,samples,{'speed':0.})
    def minimum(d):
        points=a.w.kinematics(mm,np.asarray(d.q))[3];h=np.diff(a.w.reference_knots(mm,d.q[6]))
        return float(min((np.linalg.norm(np.diff(points,axis=0),axis=1)/h-1)[20:]))
    def diagnostic(d):
        return dict(energy_error_J=abs(a.energy(m,e,replace(start,drive=d))-base),
            free_compression=max(0.,-minimum(d)),material_speed_m_s=abs(d.v[6]))
    def result():
        return dict(input=old['input'],model=old['model'],environment=old['environment'],sources=origin_sources,
            initial_state=asdict(start),final_state=asdict(s),states=states,uniform_samples=samples,intervals=rows,events=events,peaks=peaks,
            completed=failure is None and s.drive.time>=.4-1e-12,failure=failure,accepted_end_s=s.drive.time,
            tolerance=tolerance,energy_gate_J=old['energy_gate_J'],energy_passed=bool(rows) and peaks['energy_error_J']<=old['energy_gate_J'],
            sources_unchanged=origin_sources==sources(),wall_s=time.perf_counter()-began,physical_route_qualified=False)
    try:
        with held.installed():
            while s.drive.time<.4-1e-12:
                if time.perf_counter()-began>600:raise RuntimeError('Full capacity campaign case review budget')
                now=s.drive.time;isheld=s.modes==(2,0) and pending is None
                name='free_span_retaut' if slack else 'free_span_slack'
                def root(d):
                    value=minimum(d)
                    return (-1e-14 if slack else 1e-14) if abs(d.time-now)<1e-14 and abs(value)<1e-12 else value
                s,row=advance(m,e,s,min(.01,.4-now),fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,
                    tolerance=tolerance,maximum_step=.001,capacity_release=pending,
                    mechanical_jacobian='brake-only-local' if isheld else 'finite',error_scale='brake-guide-v1' if isheld else 'uniform',
                    diagnostics=diagnostic,state_events=((name,root,1 if slack else -1),))
                rows.append(row);states.append(asdict(s));pending=None
                for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
                event=row['event']
                if event:
                    events.append(dict(time_s=s.drive.time,event=event,incoming_modes=s.modes))
                    if event==name:slack=not slack
                    elif event.endswith('capacity'):pending=event
                    elif event.endswith('zero_slip'):
                        s=zero.join(m,e,s,event,(0.,145.),fixed);states.append(asdict(s))
                    else:raise RuntimeError('Unexpected campaign event '+event)
                    if len(events)>20:raise RuntimeError('Capacity campaign event chatter')
                # Preserve every accepted restart boundary even on interruption.
                (output/'checkpoint.json').write_text(artifact_json.dumps({**result(),'pending_capacity_release':pending,'slack':slack}),encoding='utf-8')
                print(dict(tolerance=tolerance,time_s=s.drive.time,event=event,modes=s.modes,wall_s=time.perf_counter()-began),flush=True)
    except Exception as exc:failure=repr(exc)
    answer=result();(output/'summary.json').write_text(artifact_json.dumps(answer),encoding='utf-8');return answer


def comparison(A,B):
    for row in (A,B):
        if not all(row[k] for k in ('completed','energy_passed','sources_unchanged')):raise ValueError('Complete conservative source-frozen cases required')
    for key in ('input','model','environment','initial_state','sources'):
        if A[key]!=B[key]:raise ValueError('Identical comparison '+key+' required')
    expected=np.arange(41)*.01
    for row in (A,B):
        times=np.array([x['time_s'] for x in row['uniform_samples']])
        if times.shape!=expected.shape or np.max(abs(times-expected))>1e-9:raise ValueError('Full common clock required')
    outputs=observe.compare(A,B);ea,eb=A['events'],B['events']
    event_ok=[x['event'] for x in ea]==[x['event'] for x in eb]
    event_error=max([abs(x['time_s']-y['time_s']) for x,y in zip(ea,eb)]+[0.]) if event_ok else None
    peaks={}
    for key,absolute,relative in [('guide_force_norm_N',2.,.005),('receiver_force_norm_N',2.,.005),('material_speed_m_s',.005,0.)]:
        x,y=A['peaks'][key],B['peaks'][key];gate=absolute+relative*max(x,y)
        peaks[key]=dict(error=abs(x-y),gate=gate,passed=abs(x-y)<=gate)
    passed=outputs['passed'] and event_ok and event_error<=.0001 and all(x['passed'] for x in peaks.values())
    return dict(passed=passed,outputs=outputs,events=dict(matching=event_ok,maximum_s=event_error,gate_s=.0001),peaks=peaks,
        scope='Temporal/event/peak comparison of this supported 810 kN disturbance only; spatial and full mission qualification remain separate.')


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh campaign required')
    old,m,e,template,fixed=loader.load(args.input);a=loader.cp.a;before=sources();args.output.mkdir();began=time.perf_counter()
    if not old['energy_passed'] or not old['sources_unchanged']:raise ValueError('Retained conservative fixture required')
    if any(old['sources'].get(k)!=v for k,v in a.source_manifest().items()):raise ValueError('Unchanged physical sources required')
    if artifact_json.normalize(asdict(m))!=old['model']:raise ValueError('Exact physical model required')
    start=a.restart.restore(loader.cp.legacy.native_template(template),old['initial_state'])
    if start.drive.time!=0.:raise ValueError('Actual pre-disturbance clock required')
    protocol=dict(scope=__doc__,sources=before,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
        tolerances=[1e-6,1e-7],horizon_s=.4,case_budget_s=600.,campaign_budget_s=1800.,interval_budget_s=120.,
        gates='Existing N-output-v1 histories; 0.1 ms events; 2 N + 0.5% peaks; original whole-case energy gate',
        review='Previous suffix completes physical release/recapture; full initial-state temporal comparison replaces isolated solver tuning.')
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    # Compile the unchanged force/mass and guarded held response outside the
    # 120 s interval review. Warmup remains included in whole campaign cost.
    y,rhs,_=a.d.interval(m,start.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
    rhs(y)
    with held.installed():rhs(y)
    from scripts import n09_brake_only_tangent as tangent
    prepared=tangent.Prepared(m,e,start.drive,fixed);prepared.evaluate(m,e,start.drive,fixed,False)
    warmup=time.perf_counter()-began
    results=[]
    for name,tol in [('base',1e-6),('time',1e-7)]:
        if time.perf_counter()-began>1800:raise RuntimeError('Campaign review budget')
        out=args.output/name;out.mkdir();row=run(old,m,e,start,fixed,tol,out,before);results.append(row)
        if not all(row[k] for k in ('completed','energy_passed','sources_unchanged')):break
    report=dict(cases=[{k:r[k] for k in ('completed','failure','accepted_end_s','energy_passed','wall_s')} for r in results],
        comparison=comparison(*results) if len(results)==2 and all(r['completed'] and r['energy_passed'] and r['sources_unchanged'] for r in results) else None,
        wall_s=time.perf_counter()-began,warmup_s=warmup,full_N09_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print(report,flush=True)


if __name__=='__main__':main()
