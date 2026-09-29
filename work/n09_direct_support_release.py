"""Early direct-route stability screen: remove the declared artificial supports.

Start from the same source-verified supported equilibrium, with zero velocity,
then remove transverse/attitude constraints without moving any mass or changing
strap lengths. This is not an articulated-body or complete free-mission seal.
"""
from dataclasses import asdict,replace
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,n09_zero_slip_join as join,artifact_json


def run(receipt,duration=.2,tolerance=1e-6):
    setup_started=time.perf_counter()
    encoded=cp.from_initial_receipt(json.loads(receipt.read_text()))
    c,m,e,s,old_fixed,base,phase,control,report=cp.unpack(encoded)
    before={**cp.sources(),'work/n09_direct_support_release.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    start=s;began=time.perf_counter();failure=None;frames=[];intervals=[];peaks={};fixed=()
    # Fresh checkpoint imports do not execute the compiled mechanical RHS.
    # Compile/evaluate it explicitly before the unchanged per-interval budget;
    # include all setup cost in the reported whole-case wall time.
    warm_started=time.perf_counter()
    y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=120.,brake_capacity=145.)
    rhs(y)
    warm_wall=time.perf_counter()-warm_started
    def diagnostic(d):
        mm=m.mechanical;q=np.asarray(d.q);v=np.asarray(d.v)
        return dict(energy_error_J=abs(cp.a.energy(m,e,replace(s,drive=d))-base),
            carrier_rotation_rad=float(np.linalg.norm(q[3:6])),person_rotation_rad=float(np.linalg.norm(q[mm.size-5:mm.size-2])),
            carrier_speed_m_s=float(np.linalg.norm(v[:3])),person_speed_m_s=float(np.linalg.norm(v[mm.size-8:mm.size-5])),
            carrier_angular_speed_rad_s=float(np.linalg.norm(v[3:6])),person_angular_speed_rad_s=float(np.linalg.norm(v[mm.size-5:mm.size-2])),
            person_drop_m=float(start.drive.q[mm.size-7]-q[mm.size-7]))
    def save():frames.append(dict(time_s=s.drive.time,state=asdict(s),outputs=diagnostic(s.drive)))
    save()
    try:
        while s.drive.time<duration-1e-11:
            if time.perf_counter()-began>600.:raise RuntimeError('Support-release 600 s investigation review budget')
            s,row=stiff.advance(m,e,s,min(.01,duration-s.drive.time),fixed=fixed,clutch_capacity=120.,brake_capacity=145.,isolated=True,
                tolerance=tolerance,maximum_step=.001,method='Radau',mechanical_jacobian='finite',diagnostics=diagnostic)
            intervals.append(row)
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            if row['event']:
                if row['event'].endswith('zero_slip'):s=join.join(m,e,s,row['event'],(120.,145.),fixed)
                else:raise RuntimeError('Unqualified free-support event: '+row['event'])
            save()
            print(dict(time_s=s.drive.time,outputs=frames[-1]['outputs'],wall_s=time.perf_counter()-began),flush=True)
    except Exception as error:failure=repr(error)
    heat=sum(s.drive.circuit[3:])+s.drive.brake_heat+s.drive.clutch_heat+s.drive.environment_heat
    gate=1e-6+1e-5*max(1.,heat,report['total_mass_kg']*9.81*abs(diagnostic(s.drive)['person_drop_m']))
    after={**cp.sources(),'work/n09_direct_support_release.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return dict(completed=failure is None,failure=failure,duration_s=duration,accepted_end_s=s.drive.time,frames=frames,intervals=intervals,peaks=peaks,
        energy_gate_J=gate,energy_passed=peaks.get('energy_error_J',float('inf'))<=gate,sources=before,sources_unchanged=before==after,
        input_receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),input=c,model=asdict(m),removed_support_indices=old_fixed,
        full_free_body_qualified=False,scope=__doc__,explicit_rhs_warmup_s=warm_wall,wall_s=time.perf_counter()-setup_started)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    args.output.mkdir(parents=True)
    (args.output/'protocol.json').write_text(artifact_json.dumps(dict(duration_s=.2,budget_s=600.,tolerance=1e-6,scope=__doc__)),encoding='utf-8')
    r=run(args.initial);(args.output/'raw.json').write_text(artifact_json.dumps(r),encoding='utf-8')
    print({k:r[k] for k in ('completed','failure','energy_passed','sources_unchanged','peaks','wall_s')},flush=True)
