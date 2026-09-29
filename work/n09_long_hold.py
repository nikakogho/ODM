"""Longer supported brake-only hold from an unchanged physical V3 end state.

Numerical-method extension, not source-identical replay or free suspension.
All physical equations/model/environment are verified before importing state.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,json,hashlib,time
import numpy as np
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,artifact_json
from work import n09_routed_retrieval_campaign as observe


def load(path):
    old=json.loads(path.read_text())
    if not all(old.get(k) is True for k in ('completed','sources_unchanged','energy_passed','development_passed')):raise ValueError('Complete admissible development origin required')
    if any(old['sources'].get(k)!=v for k,v in cp.a.source_manifest().items()):raise ValueError('Physical equations changed')
    m,e,template,_=cp.a.build(old['input']);mm=m.mechanical
    if artifact_json.normalize(asdict(m))!=old['model']:raise ValueError('Model/input mismatch')
    receiver=cp.a.e.Spring(cp.a.e.Point('world',(0.,0.,0.)),cp.a.e.Point('hook'),0.,100000.,100.)
    e=cp.a.restart.restore(cp.legacy.native_template(replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))),old['environment'])
    template=replace(template,modes=(0,0));s=cp.a.restart.restore(cp.legacy.native_template(template),old['final_state']);start=cp.a.restart.restore(cp.legacy.native_template(template),old['initial_state'])
    fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3)
    if not s.drive.isolated or s.modes!=(2,0):raise ValueError('Actual isolated brake-only origin required')
    return old,m,e,s,fixed,cp.a.energy(m,e,start)


def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--duration',type=float,default=10.);p.add_argument('--tolerance',type=float,default=1e-6);p.add_argument('--budget',type=float,default=600.)
    args=p.parse_args()
    if args.output.exists() or not 0<args.duration<=60 or not 0<args.budget<=1800:raise ValueError('Fresh bounded hold required')
    args.output.mkdir();began=time.perf_counter();before=cp.sources();old,m,e,s,fixed,base=load(args.input);origin=s
    protocol=dict(scope=__doc__,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),sources=before,
        instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),start_s=s.drive.time,duration_s=args.duration,
        tolerance=args.tolerance,maximum_step_s=.005,interval_s=.05,budget_s=args.budget,position_gate_m=.01,speed_gate_m_s=.005,
        energy_gate_J=old['energy_gate_J'],comparison_gates='Unchanged N-output-v1 on 10 ms common-clock observations')
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    warm=time.perf_counter()-began;intervals=[];samples=[];hold={'speed':0.};peaks={};failure=None;next_print=s.drive.time
    advance=observe.observer(stiff.advance,samples,hold)
    def diagnostic(d):return dict(energy_error_J=abs(cp.a.energy(m,e,replace(s,drive=d))-base),hold_displacement_m=abs(d.q[m.mechanical.size-7]-origin.drive.q[m.mechanical.size-7]))
    try:
        while s.drive.time<origin.drive.time+args.duration-1e-10:
            if time.perf_counter()-began>args.budget:raise RuntimeError('Long-hold review budget')
            dt=min(.05,origin.drive.time+args.duration-s.drive.time)
            s,row=advance(m,e,s,dt,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=args.tolerance,
                maximum_step=.005,mechanical_jacobian='brake-only-local',diagnostics=diagnostic)
            intervals.append(row)
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            if row['event'] is not None:raise RuntimeError('Unexpected hold transition: '+row['event'])
            if s.drive.time>=next_print:
                print(dict(time_s=s.drive.time,wall_s=time.perf_counter()-began,peak_speed_m_s=hold['speed'],energy_error_J=peaks['energy_error_J']),flush=True);next_print+=1.
    except Exception as error:failure=repr(error)
    checks=dict(complete=failure is None,energy=peaks.get('energy_error_J',float('inf'))<=old['energy_gate_J'],
        speed=hold['speed']<=.005,position=peaks.get('hold_displacement_m',float('inf'))<=.01,sources=before==cp.sources())
    result=dict(protocol=protocol,input=old['input'],model=old['model'],environment=old['environment'],report=old['report'],
        initial_state=asdict(origin),final_state=asdict(s),uniform_samples=samples,intervals=intervals,peaks=peaks,
        peak_speed_m_s=hold['speed'],accepted_end_s=s.drive.time,completed=failure is None,failure=failure,checks=checks,
        passed=all(checks.values()),wall_s=time.perf_counter()-began,warmup_s=warm,sources_unchanged=before==cp.sources(),scope=__doc__)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('completed','failure','checks','passed','wall_s')},flush=True)
    raise SystemExit(0 if result['passed'] else 1)


if __name__=='__main__':main()
