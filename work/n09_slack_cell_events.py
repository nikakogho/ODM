"""Bounded individual-element slack event handling for the retained bottleneck.

Question: do unresolved short-cell Kelvin-Voigt branch crossings cause the
failed collocation iterations? Locate each cell's zero-strain transition and
restart the unchanged force law there. No position/velocity projection, no
new damping and one shared 120 s budget for the full requested 10 ms.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,hashlib,time
import numpy as np
from scripts import artifact_json,n05_stiff_interval as stiff,n09_held_response as held,n09_brake_only_tangent as tangent
from work import n09_branch_matrix_probe as loader,n09_direct_probe as probe


def event_functions(strains,start_time,taut):
    result=[]
    for i,on in enumerate(taut):
        def root(d,i=i,on=bool(on)):
            value=float(strains(d)[i])
            # Choose the entered side only at the exact restart clock. No
            # state or force is nudged; it prevents rediscovering the old root.
            if abs(d.time-start_time)<1e-14 and abs(value)<1e-12:return 1e-14 if on else -1e-14
            return value
        result.append((f'cell_{i}_'+('slack' if on else 'taut'),root,-1 if on else 1))
    return tuple(result)


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--tolerance',type=float,default=1e-6);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh cell event trial required')
    old,m,e,start,fixed=loader.load(args.input);a=loader.cp.a;before=probe.sources();args.output.mkdir();began=time.perf_counter()
    if any(old['sources'].get(k)!=v for k,v in a.source_manifest().items()) or artifact_json.normalize(asdict(m))!=old['model']:raise ValueError('Exact physical source/model required')
    protocol=dict(scope=__doc__,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),sources=before,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),held_sha256=hashlib.sha256(Path(held.__file__).read_bytes()).hexdigest(),
        duration_s=.01,tolerance=args.tolerance,shared_interval_budget_s=120.,maximum_cell_events=100,heat_gate_J=10*args.tolerance,
        energy_gate_J=old['energy_gate_J'],method='Radau',error_scale='brake-guide-v1')
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    y,rhs,_=a.d.interval(m,start.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    with held.installed():rhs(y)
    prepared=tangent.Prepared(m,e,start.drive,fixed);prepared.evaluate(m,e,start.drive,fixed,False)
    warm=time.perf_counter()-began;base=a.energy(m,e,start);budget=stiff.EvaluationBudget(wall_s=120.)
    def strains(d):
        points=a.w.kinematics(m.mechanical,np.asarray(d.q))[3];h=np.diff(a.w.reference_knots(m.mechanical,d.q[6]))
        return np.linalg.norm(np.diff(points,axis=0),axis=1)/h-1
    def diagnostic(d):return dict(energy_error_J=abs(a.energy(m,e,replace(start,drive=d))-base))
    s=start;taut=strains(s.drive)>0;events=[];rows=[];states=[asdict(s)];failure=None;target=start.drive.time+.01
    try:
        with held.installed():
            while s.drive.time<target-1e-12:
                if len(events)>=100:raise RuntimeError('Individual cell event chatter review')
                remaining=120-(time.perf_counter()-budget.began)
                if remaining<=0:raise RuntimeError('Shared cell event interval budget')
                s,row=stiff._advance(m,e,s,target-s.drive.time,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,
                    tolerance=args.tolerance,maximum_step=.001,method='Radau',mechanical_jacobian='brake-only-local',error_scale='brake-guide-v1',
                    diagnostics=diagnostic,state_events=event_functions(strains,s.drive.time,taut),heat_error_limit=10*args.tolerance,
                    wall_budget=remaining,_budget=budget)
                rows.append(row);states.append(asdict(s));event=row['event']
                if event:
                    if not event.startswith('cell_'):raise RuntimeError('Physical port event requires separate continuation: '+event)
                    index=int(event.split('_')[1]);taut[index]=not taut[index]
                    events.append(dict(time_s=s.drive.time,event=event,strains=strains(s.drive)))
                    print(dict(time_s=s.drive.time,event=event,wall_s=time.perf_counter()-budget.began),flush=True)
                (args.output/'checkpoint.json').write_text(artifact_json.dumps(dict(final_state=asdict(s),states=states,events=events,intervals=rows)),encoding='utf-8')
    except Exception as exc:failure=repr(exc)
    peak=max([r['accepted_midpoint_diagnostic_peaks']['energy_error_J'] for r in rows]+[0.])
    result=dict(protocol=protocol,input=old['input'],model=old['model'],environment=old['environment'],sources=before,
        initial_state=asdict(start),final_state=asdict(s),states=states,events=events,intervals=rows,failure=failure,
        completed=failure is None and s.drive.time>=target-1e-12,accepted_end_s=s.drive.time,
        energy_passed=bool(rows) and peak<=old['energy_gate_J'],energy_gate_J=old['energy_gate_J'],peak_energy_error_J=peak,
        warmup_s=warm,wall_s=time.perf_counter()-began,counts=budget.counts,sources_unchanged=before==probe.sources(),
        full_slack_scenario_qualified=False)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('completed','failure','accepted_end_s','energy_passed','wall_s','counts')},flush=True)


if __name__=='__main__':main()
