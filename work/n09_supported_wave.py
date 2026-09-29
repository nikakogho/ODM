"""Supported fixed-material unloading/re-tension diagnostic, not a mission.

An explicit initial velocity perturbation supplies measured kinetic energy.
The real 145 Nm brake remains; a capacity event is a physical outcome, not
permission to increase its rating or silently continue a held-mode solution.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,time,hashlib
import numpy as np
from scripts import n09_direct_initial as initial,n05_stiff_interval as stiff,artifact_json
from work import n09_routed_retrieval_campaign as observe,n09_direct_probe as probe


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--free-cells',type=int,default=4)
    p.add_argument('--ea',type=float,default=250000.);p.add_argument('--speed',type=float,default=1.);p.add_argument('--tolerance',type=float,default=1e-6)
    p.add_argument('--duration',type=float,default=.4);p.add_argument('--error-scale',choices=['uniform','brake-guide-v1'],default='uniform');args=p.parse_args()
    if args.output.exists() or not 0<args.duration<=1 or not 0<args.speed<=2:raise ValueError('Fresh bounded wave probe required')
    args.output.mkdir();before=probe.sources();began=time.perf_counter()
    protocol=dict(scope=__doc__,free_cells=args.free_cells,contact_cells=16,ea_N=args.ea,initial_speed_m_s=args.speed,
        duration_s=args.duration,tolerance=args.tolerance,error_scale=args.error_scale,maximum_step_s=.001,interval_s=.01,case_budget_s=600.,interval_budget_s=120.,
        event_gate_s=.0001,energy_gate_rule='1e-6 + 1e-5 * max(1, added kinetic energy, generated heat)',sources=before,
        instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    try:c,m,e,s,fixed,report=initial.fixture(16,free_cells=args.free_cells,ea_N=args.ea)
    except Exception as error:
        (args.output/'summary.json').write_text(artifact_json.dumps(dict(completed=False,failure=repr(error),phase='initialization',protocol=protocol)),encoding='utf-8');raise
    mm=m.mechanical;q=np.array(s.drive.q);v=np.array(s.drive.v);equilibrium=s
    v[1]=args.speed;v[mm.size-7]=args.speed
    knots=initial.a.w.reference_knots(mm,q[6]);fraction=np.clip((knots-.18)/(q[6]-.18),0.,1.)
    for i in range(mm.cells):v[8+3*i]=args.speed*(1-fraction[i+1])
    s=replace(s,drive=replace(s.drive,v=tuple(v),mode='brake',isolated=True),modes=(2,0));start=s
    added=initial.a.energy(m,e,s)-initial.a.energy(m,e,equilibrium);base=initial.a.energy(m,e,s)
    def strains(d):
        x=np.asarray(d.q)[7:7+3*mm.cells].reshape(mm.cells,3);points=initial.a.w.kinematics(mm,np.asarray(d.q))[3]
        h=np.diff(initial.a.w.reference_knots(mm,d.q[6]));return np.linalg.norm(np.diff(points,axis=0),axis=1)/h-1.
    def minimum(d):return float(min(strains(d)[20:]))
    def diagnostic(d):
        return dict(energy_error_J=abs(initial.a.energy(m,e,replace(s,drive=d))-base),free_compression=max(0.,-minimum(d)),
            free_extension=max(strains(d)[20:]),person_speed_m_s=abs(d.v[mm.size-7]))
    samples=[];hold={'speed':0.};advance=observe.observer(stiff.advance,samples,hold);intervals=[];events=[];peaks={};failure=None;outcome='horizon';slack=False;boundary=0.
    try:
        while s.drive.time<args.duration-1e-11:
            if time.perf_counter()-began>600:raise RuntimeError('Supported wave review budget')
            now=s.drive.time;direction=1 if slack else -1;name='free_span_retaut' if slack else 'free_span_slack'
            def root(d):
                value=minimum(d)
                return (-1e-14 if slack else 1e-14) if abs(d.time-now)<1e-14 and abs(value)<1e-12 else value
            s,row=advance(m,e,s,min(.01,args.duration-now),fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=args.tolerance,
                maximum_step=.001,mechanical_jacobian='brake-only-local',error_scale=args.error_scale,diagnostics=diagnostic,state_events=((name,root,direction),))
            intervals.append(row)
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            if row['event']:
                events.append(dict(time_s=s.drive.time,event=row['event']))
                if row['event']==name:slack=not slack
                else:outcome=row['event'];break
                if len(events)>50:raise RuntimeError('Slack event chatter review')
            if s.drive.time>=boundary:
                print(dict(time_s=s.drive.time,wall_s=time.perf_counter()-began,event=row['event'],minimum_free_strain=minimum(s.drive)),flush=True);boundary+=.05
    except Exception as error:failure=repr(error)
    heat=sum(s.drive.circuit[3:])+s.drive.brake_heat+s.drive.clutch_heat+s.drive.environment_heat;gate=1e-6+1e-5*max(1.,added,heat)
    result=dict(protocol=protocol,input=c,model=asdict(m),environment=asdict(e),report=report,equilibrium_state=asdict(equilibrium),initial_state=asdict(start),final_state=asdict(s),
        uniform_samples=samples,intervals=intervals,events=events,peaks=peaks,added_kinetic_energy_J=added,energy_gate_J=gate,energy_passed=peaks.get('energy_error_J',float('inf'))<=gate,
        accepted_end_s=s.drive.time,completed=failure is None and outcome=='horizon',numerically_reached_outcome=failure is None,outcome=outcome,failure=failure,
        slack_observed=any(x['event']=='free_span_slack' for x in events),retaut_observed=any(x['event']=='free_span_retaut' for x in events),
        sources=before,sources_unchanged=before==probe.sources(),wall_s=time.perf_counter()-began,scope=__doc__)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('completed','outcome','failure','slack_observed','retaut_observed','energy_passed','wall_s')},flush=True)


if __name__=='__main__':main()
