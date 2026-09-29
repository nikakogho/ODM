"""Full-state fresh-process restart comparison; optional ten-second hold.

Prospective 1200 s hold budget plus 300 s each short restart leg. The existing
ideal inlet and external transverse/attitude supports remain explicitly in use.
No launch, free-suspension stability or physical route qualification is earned.
"""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from scripts import n09_routed_checkpoint as checkpoint,n05_stiff_interval as stiff,artifact_json


def advance(encoded,duration,budget=1200.):
    c,m,e,s,fixed,control,base,_=checkpoint.unpack(encoded)
    if not control['isolated'] or not control['released']:raise ValueError('Actual completed isolation required')
    begin=time.perf_counter();target=s.drive.time+duration;start=s;rows=[];peaks={};failure=None
    def diagnostic(d):
        return dict(energy_error_J=abs(checkpoint.a.energy(m,e,replace(s,drive=d))-base),
            person_speed_m_s=float(np.linalg.norm(d.v[m.mechanical.size-8:m.mechanical.size-5])),
            carrier_speed_m_s=float(np.linalg.norm(d.v[:3])),current_A=abs(d.circuit[0]))
    try:
        while s.drive.time<target-1e-10:
            if time.perf_counter()-begin>budget:raise RuntimeError('Declared isolated hold/restart budget')
            s,row=stiff.advance(m,e,s,min(.02,target-s.drive.time),fixed=fixed,clutch_capacity=0.,brake_capacity=145.,isolated=True,
                tolerance=1e-6,maximum_step=.001,method='Radau',diagnostics=diagnostic)
            rows.append(row)
            for key,value in row['accepted_midpoint_diagnostic_peaks'].items():peaks[key]=max(peaks.get(key,0.),value)
            if row['event']:raise RuntimeError('Unexpected hold transition: '+row['event'])
            if len(rows)%50==0:print(dict(hold_elapsed_s=s.drive.time-start.drive.time,peaks=peaks,wall_s=time.perf_counter()-begin),flush=True)
    except Exception as error:failure=repr(error)
    gate=1e-6+1e-5*max(1.,control['moving_mass_kg']*9.81*.05,sum(s.drive.circuit[3:])+s.drive.brake_heat+s.drive.clutch_heat+s.drive.environment_heat)
    final=checkpoint.pack(c,m,e,s,fixed,control,base)
    return dict(completed=failure is None,failure=failure,duration_s=duration,accepted_end_s=s.drive.time,
        initial_state=asdict(start),final_state=asdict(s),peaks=peaks,energy_gate_J=gate,energy_passed=peaks.get('energy_error_J',float('inf'))<=gate,
        hold_passed=failure is None and peaks.get('person_speed_m_s',float('inf'))<=.005,intervals=rows,
        checkpoint=final,wall_s=time.perf_counter()-begin)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--worker',type=Path);parser.add_argument('--output',type=Path);parser.add_argument('--hold',action='store_true')
    args=parser.parse_args()
    if args.worker:
        result=advance(args.worker.read_text(),.06,300.)
        args.output.write_text(artifact_json.dumps(result));return
    out=Path('work/n09-routed-hold-restart-v1')
    if out.exists():raise ValueError('Fresh output required')
    source={**checkpoint.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    run=json.loads(Path('work/n09-routed-retrieval-campaign-v3/base16.json').read_text())
    encoded=checkpoint.from_completed_run(run);out.mkdir();(out/'initial.json').write_text(encoded)
    whole=advance(encoded,.1,300.);(out/'whole.json').write_text(artifact_json.dumps(whole))
    prefix=advance(encoded,.04,300.);(out/'prefix.json').write_text(artifact_json.dumps(prefix))
    if not whole['completed'] or not prefix['completed']:raise RuntimeError('Short hold prerequisite failed')
    (out/'split.json').write_text(prefix['checkpoint'])
    child=subprocess.run([sys.executable,'-m','work.n09_routed_hold_restart','--worker',str(out/'split.json'),'--output',str(out/'suffix.json')],
        capture_output=True,text=True,timeout=360)
    (out/'worker.log').write_text(child.stdout+child.stderr)
    if child.returncode:raise RuntimeError('Fresh-process continuation failed')
    suffix=json.loads((out/'suffix.json').read_text());wa=whole['final_state'];wb=suffix['final_state']
    differences={key:float(np.max(abs(np.asarray(wa['drive'][key])-np.asarray(wb['drive'][key])))) for key in ('q','v','circuit')}
    differences.update({key:abs(wa['drive'][key]-wb['drive'][key]) for key in ('time','brake_heat','clutch_heat','environment_heat')})
    differences['projection_work']=abs(wa['projection_work']-wb['projection_work'])
    restart_passed=suffix['completed'] and whole['energy_passed'] and suffix['energy_passed'] and max(differences.values())<=1e-8
    result=dict(restart_passed=restart_passed,restart_differences= differences,restart_gate=1e-8,scope=__doc__)
    if restart_passed and args.hold:
        hold=advance(encoded,10.);(out/'hold.json').write_text(artifact_json.dumps(hold))
        result.update(hold={key:hold[key] for key in ('completed','failure','hold_passed','energy_passed','peaks','wall_s')})
    else:result['hold']='Not run: long ideal-inlet hold deferred until the physical spool route is selected; no long-hold credit.'
    result['sources']=source;result['sources_unchanged']=source=={**checkpoint.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    result['physical_route_qualified']=False;result['full_mission_qualified']=False
    (out/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True)


if __name__=='__main__':main()
