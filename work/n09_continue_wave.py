"""One exact-state continuation after an explicit wave whole-case budget stop.

No re-initialization, new impulse, material change or tolerance change. The old
failure remains separate; the additional driver is an explicit source-bound
continuation implementation, not a claim of identical whole-program sources.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,json,time,hashlib
import numpy as np
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,artifact_json
from work import n09_direct_probe as probe,n09_routed_retrieval_campaign as observe
from scripts import n09_wave_continuation as continuation


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh continuation required')
    old=json.loads(args.input.read_text());before=probe.sources()
    if old['completed'] or old['failure']!="RuntimeError('Supported wave review budget')" or not old['energy_passed'] or not old['sources_unchanged'] or old['sources']!=before:raise ValueError('Source-identical accepted whole-case budget stop required')
    args.output.mkdir();began=time.perf_counter();protocol=old['protocol']
    m,e,template,_=cp.a.build(old['input']);mm=m.mechanical
    if artifact_json.normalize(asdict(m))!=old['model']:raise ValueError('Exact model required')
    receiver=cp.a.e.Spring(cp.a.e.Point('world',(0.,0.,0.)),cp.a.e.Point('hook'),0.,100000.,100.)
    e=cp.a.restart.restore(cp.legacy.native_template(replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))),old['environment'])
    restore=lambda x:cp.a.restart.restore(cp.legacy.native_template(replace(template,modes=(2,0))),x)
    s=restore(old['final_state']);start=restore(old['initial_state']);origin=s;base=cp.a.energy(m,e,start)
    fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    review=dict(scope=__doc__,old_input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),sources=before,
        start_s=s.drive.time,target_s=protocol['duration_s'],additional_budget_s=400.,total_review_budget_s=1050.,
        driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),combiner_sha256=hashlib.sha256(Path(continuation.__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(review),encoding='utf-8')
    y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    events=list(old['events']);slack=old['slack_observed'] and (not old['retaut_observed'] or events[-1]['event']=='free_span_slack')
    intervals=[];samples=[];hold={'speed':0.};peaks=dict(old['peaks']);advance=observe.observer(stiff.advance,samples,hold);failure=None;outcome='horizon'
    def strains(d):
        points=cp.a.w.kinematics(mm,np.asarray(d.q))[3];h=np.diff(cp.a.w.reference_knots(mm,d.q[6]));return np.linalg.norm(np.diff(points,axis=0),axis=1)/h-1
    def minimum(d):return float(min(strains(d)[20:]))
    def diagnostic(d):return dict(energy_error_J=abs(cp.a.energy(m,e,replace(s,drive=d))-base),free_compression=max(0.,-minimum(d)),free_extension=max(strains(d)[20:]),person_speed_m_s=abs(d.v[mm.size-7]))
    try:
        while s.drive.time<protocol['duration_s']-1e-11:
            if time.perf_counter()-began>400 or old['wall_s']+time.perf_counter()-began>1050:raise RuntimeError('Wave continuation review budget')
            now=s.drive.time;direction=1 if slack else -1;name='free_span_retaut' if slack else 'free_span_slack'
            def root(d):
                value=minimum(d)
                return (-1e-14 if slack else 1e-14) if abs(d.time-now)<1e-14 and abs(value)<1e-12 else value
            s,row=advance(m,e,s,min(.01,protocol['duration_s']-now),fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=protocol['tolerance'],
                maximum_step=.001,mechanical_jacobian='brake-only-local',error_scale=protocol['error_scale'],diagnostics=diagnostic,state_events=((name,root,direction),))
            intervals.append(row)
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            if row['event']:
                events.append(dict(time_s=s.drive.time,event=row['event']))
                if row['event']==name:slack=not slack
                else:outcome=row['event'];break
                if len(events)>50:raise RuntimeError('Slack event chatter review')
            print(dict(time_s=s.drive.time,wall_s=time.perf_counter()-began,event=row['event']),flush=True)
    except Exception as error:failure=repr(error)
    new={**old,'final_state':asdict(s),'uniform_samples':samples,'intervals':intervals,'events':events,'peaks':peaks,
        'accepted_end_s':s.drive.time,'completed':failure is None and outcome=='horizon','numerically_reached_outcome':failure is None,'outcome':outcome,'failure':failure,
        'energy_passed':peaks['energy_error_J']<=old['energy_gate_J'],'slack_observed':any(x['event']=='free_span_slack' for x in events),'retaut_observed':any(x['event']=='free_span_retaut' for x in events),
        'sources_unchanged':before==probe.sources(),'wall_s':time.perf_counter()-began,'continuation_review':review,'continuation_origin_state':asdict(origin)}
    result=continuation.retain_then_combine(old,new,asdict(origin),args.output)
    (args.output/'combined.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:result[k] for k in ('completed','failure','energy_passed','wall_s')},flush=True)


if __name__=='__main__':main()
