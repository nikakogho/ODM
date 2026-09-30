"""Finite-time consequence of the FAILED strict initial acceleration gate.

This does not pass or replace that historical gate. Same 196-cell zero-speed
state, no yaw impulse, no reset or damping change. Before another spatial
trajectory, determine whether the tiny residual drives finite-time motion.
Prospective diagnostic: 20 ms, displacement <=1e-7 m, all velocity <=5e-5 m/s
(angular states reported separately: angle <=1e-7 rad, rate <=1e-5 rad/s),
global energy <=1e-6 J; 600 s total and existing 120 s interval review budget.
These tighter-than-output error allocations concern initialization drift,
not a retrospective relaxation of spatial/time/force acceptance thresholds.
"""
import argparse,hashlib,time
from pathlib import Path
from dataclasses import asdict
import numpy as np
from scripts import artifact_json
from work import n09_swivel_local_candidate as old


def run(folder,output):
    if output.exists():raise ValueError('Fresh settled-state diagnostic required')
    output.mkdir();began=time.perf_counter();m,e,s,fixed=old.load(folder,196);initial=s;a=old.base.a;mm=m.mechanical
    files=[Path(__file__),folder/'196.json',Path(old.__file__),Path(old.base.__file__),Path(old.local.__file__),Path(old.base.response.__file__),Path(old.base.tangent.__file__)]
    sources={**old.base.probe.initial.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    result=dict(scope=__doc__,passed=False,sources=sources,static_acceleration_gate_passed=False,limits=dict(position_m=1e-7,velocity_m_s=5e-5,angle_rad=1e-7,angular_rate_rad_s=1e-5,energy_J=1e-6),budget_s=600)
    (output/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    rows=[];samples=[asdict(s)];E=a.energy(m,e,s);q0=np.asarray(s.drive.q);linear=np.r_[0:3,7:7+3*mm.cells,mm.size-8:mm.size-5];angles=np.array([3,4,5,mm.guide_index,mm.swivel_index,mm.size-5,mm.size-4,mm.size-3,mm.size-2,mm.size-1])
    def diagnostic(d):
        q=np.asarray(d.q);v=np.asarray(d.v)
        return dict(position_m=float(max(abs(q[linear]-q0[linear]))),velocity_m_s=float(max(abs(v[linear]))),angle_rad=float(max(abs(q[angles]-q0[angles]))),angular_rate_rad_s=float(max(abs(v[angles]))),energy_J=abs(a.energy(m,e,a.h.State(d))-E))
    try:
        if any(s.drive.v):raise ValueError('Exactly zero initial velocities required')
        old.local.Prepared(m,e,s.drive,fixed).evaluate(s.drive,False)
        y,rhs,_=a.d.interval(m,s.drive,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        with old.base.response.installed():rhs(y)
        result['preparation_s']=time.perf_counter()-began
        while s.drive.time<.02-1e-12:
            if time.perf_counter()-began>600:raise RuntimeError('Settled-state diagnosis budget')
            now=s.drive.time;stop=min(.02,now+.005);times=np.clip(np.linspace(.001,.005,5),0.,stop-now)
            with old.local.installed(),old.base.tangent.installed(m,e,s,fixed) as prepared,old.base.response.installed(),old.base.installed(mm,prepared.active):
                s,row=old.base.probe.stiff.advance(m,e,s,stop-now,fixed=fixed,clutch_capacity=0.,brake_capacity=145.,isolated=True,tolerance=1e-7,maximum_step=.001,diagnostics=diagnostic,sample_times=times,on_sample=lambda x:samples.append(asdict(x)))
            rows.append(row);print(dict(time_s=s.drive.time,event=row['event'],wall_s=time.perf_counter()-began),flush=True)
            (output/'prefix.json').write_text(artifact_json.dumps(dict(state=asdict(s),rows=rows,samples=samples)),encoding='utf-8')
            if row['event']:raise RuntimeError('Unexpected settled-state event')
        peaks={k:max([diagnostic(initial.drive)[k]]+[r['accepted_midpoint_diagnostic_peaks'][k] for r in rows]) for k in result['limits']}
        result.update(peaks=peaks,checks={k:peaks[k]<=limit for k,limit in result['limits'].items()});result['passed']=all(result['checks'].values()) and len(samples)==21
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,final_time_s=s.drive.time,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=600
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='sources'},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.input,a.output)['passed'] else 1)
