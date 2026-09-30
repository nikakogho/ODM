"""One bounded existing-BDF check of the routed 10 ms slack bottleneck.

Falsifiable question: does a single-state multistep Newton solve cross the
short-element active-set transitions that defeat three-stage Radau? Reuse
the existing initialized BDF and exact held response, with unchanged force,
error allocation, event and independent heat gates. No new physical damping.
Two tolerances are required; this does not qualify the full slack scenario.
"""
from dataclasses import asdict,replace
from pathlib import Path
import argparse,hashlib,time
import numpy as np
from scripts import artifact_json,n05_stiff_interval as stiff,n09_held_response as held,n09_brake_only_tangent as tangent
from work import n09_branch_matrix_probe as loader,n09_direct_probe as probe


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh BDF diagnostic required')
    old,m,e,start,fixed=loader.load(args.input);a=loader.cp.a;before=probe.sources();args.output.mkdir();began=time.perf_counter()
    if any(old['sources'].get(k)!=v for k,v in a.source_manifest().items()):raise ValueError('Unchanged physical sources required')
    if artifact_json.normalize(asdict(m))!=old['model'] or not old['energy_passed']:raise ValueError('Exact conservative input required')
    protocol=dict(scope=__doc__,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),sources=before,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),held_response_sha256=hashlib.sha256(Path(held.__file__).read_bytes()).hexdigest(),
        method='BDF',tolerances=[1e-6,1e-7],duration_s=.01,interval_budget_s=120.,investigation_budget_s=600.,
        energy_gate_J=old['energy_gate_J'],maximum_step_s=.001,error_scale='brake-guide-v1')
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    y,rhs,_=a.d.interval(m,start.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    with held.installed():rhs(y)
    prepared=tangent.Prepared(m,e,start.drive,fixed);prepared.evaluate(m,e,start.drive,fixed,False)
    warm=time.perf_counter()-began;base=a.energy(m,e,start);results=[]
    def minimum(d):
        points=a.w.kinematics(m.mechanical,np.asarray(d.q))[3];h=np.diff(a.w.reference_knots(m.mechanical,d.q[6]))
        free=int(np.flatnonzero(np.asarray(m.mechanical.mesh_fractions)>0)[0]-1)
        return float(min((np.linalg.norm(np.diff(points,axis=0),axis=1)/h-1)[free:]))
    def diagnostic(d):return dict(energy_error_J=abs(a.energy(m,e,replace(start,drive=d))-base),minimum_free_strain=minimum(d))
    for tolerance in protocol['tolerances']:
        s=start;row=None;failure=None;case=time.perf_counter();samples=[]
        try:
            if time.perf_counter()-began>600:raise RuntimeError('BDF investigation review budget')
            with held.installed():
                s,row=stiff.advance(m,e,start,.01,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,
                    tolerance=tolerance,maximum_step=.001,method='BDF',mechanical_jacobian='brake-only-local',error_scale='brake-guide-v1',
                    diagnostics=diagnostic,state_events=(('free_span_retaut',minimum,1),),sample_times=np.linspace(0,.01,11),
                    on_sample=lambda d:samples.append(asdict(d)))
        except Exception as exc:failure=repr(exc)
        result=dict(tolerance=tolerance,initial_state=asdict(start),final_state=asdict(s),interval=row,samples=samples,
            completed=failure is None and s.drive.time>=start.drive.time+.01-1e-12,failure=failure,wall_s=time.perf_counter()-case)
        result['energy_passed']=row is not None and row['accepted_midpoint_diagnostic_peaks']['energy_error_J']<=old['energy_gate_J']
        results.append(result);(args.output/f'case-{tolerance}.json').write_text(artifact_json.dumps(result),encoding='utf-8')
        print({k:result[k] for k in ('tolerance','completed','failure','wall_s')},flush=True)
        if not result['completed'] or not result['energy_passed']:break
    comparison=None
    if len(results)==2 and all(r['completed'] and r['energy_passed'] for r in results):
        if any(len(r['samples'])!=11 for r in results):raise ValueError('Complete common sample clock required')
        checks={}
        for name,gate in [('q',1e-5),('v',1e-4),('circuit',1e-4)]:
            error=max(float(max(abs(np.asarray(x['drive'][name])-y['drive'][name]))) for x,y in zip(results[0]['samples'],results[1]['samples']))
            checks[name]=dict(maximum=error,gate=gate,passed=error<=gate)
        comparison=dict(checks=checks,passed=all(x['passed'] for x in checks.values()))
    result=dict(protocol=protocol,input=old['input'],model=old['model'],environment=old['environment'],sources=before,
        cases=[{k:r[k] for k in ('tolerance','completed','energy_passed','failure','wall_s')} for r in results],comparison=comparison,
        sources_unchanged=before==probe.sources(),warmup_s=warm,wall_s=time.perf_counter()-began,full_slack_scenario_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(artifact_json.dumps(result['comparison']),flush=True)


if __name__=='__main__':main()
