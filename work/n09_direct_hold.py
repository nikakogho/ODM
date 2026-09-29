"""Direct-route held equilibrium/restart evidence; no preload or motion credit."""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,json,time
import numpy as np
from scripts import n09_direct_checkpoint as checkpoint,n05_stiff_interval as stiff,artifact_json


def advance(encoded,duration=.1,tolerance=1e-6):
    c,m,e,s,fixed,base,phase,controller,report=checkpoint.unpack(encoded)
    if phase!='supported-hold':raise ValueError('Explicit initial supported-hold phase required')
    before=checkpoint.sources();start=s;began=time.perf_counter();target=s.drive.time+duration;rows=[];peaks={};failure=None
    def diagnostic(d):
        return dict(energy_error_J=abs(checkpoint.a.energy(m,e,replace(s,drive=d))-base),
            person_speed_m_s=float(np.linalg.norm(d.v[m.mechanical.size-8:m.mechanical.size-5])),
            carrier_speed_m_s=float(np.linalg.norm(d.v[:3])),material_rate_m_s=abs(d.v[6]))
    try:
        while s.drive.time<target-1e-10:
            if time.perf_counter()-began>600:raise RuntimeError('Direct hold review budget')
            s,row=stiff.advance(m,e,s,min(.02,target-s.drive.time),fixed=fixed,clutch_capacity=120.,brake_capacity=145.,isolated=True,
                tolerance=tolerance,maximum_step=.001,method='Radau',mechanical_jacobian='held',diagnostics=diagnostic)
            rows.append(row)
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            if row['event']:raise RuntimeError('Unexpected initial hold event: '+row['event'])
    except Exception as error:failure=repr(error)
    gate=1e-6+1e-5*max(1.,sum(s.drive.circuit[3:])+s.drive.brake_heat+s.drive.clutch_heat+s.drive.environment_heat)
    return dict(completed=failure is None,failure=failure,initial_state=asdict(start),final_state=asdict(s),duration_s=duration,
        accepted_end_s=s.drive.time,peaks=peaks,energy_gate_J=gate,energy_passed=peaks.get('energy_error_J',float('inf'))<=gate,
        hold_passed=failure is None and peaks.get('person_speed_m_s',float('inf'))<=.005,intervals=rows,
        checkpoint=checkpoint.pack(c,m,e,s,fixed,base),sources=before,sources_unchanged=before==checkpoint.sources(),wall_s=time.perf_counter()-began)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path);p.add_argument('--checkpoint',type=Path);p.add_argument('--duration',type=float,default=.1);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists() or bool(args.initial)==bool(args.checkpoint):raise ValueError('Fresh output and exactly one input required')
    encoded=checkpoint.from_initial_receipt(json.loads(args.initial.read_text())) if args.initial else args.checkpoint.read_text()
    result=advance(encoded,args.duration);args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');(args.output/'checkpoint.json').write_text(result['checkpoint'],encoding='utf-8')
    print({k:result[k] for k in ('completed','failure','peaks','energy_passed','hold_passed','sources_unchanged','wall_s')},flush=True)
    raise SystemExit(0 if result['completed'] and result['energy_passed'] and result['hold_passed'] and result['sources_unchanged'] else 1)
