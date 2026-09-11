"""Offline sensor-decision replay, not noisy closed-loop physical integration."""
import argparse,hashlib,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import transfer_observation_guard as guard,artifact_json
import json


def replay(trace,case):
    p=guard.Parameters();state=guard.State();first=None;unsafe=[];decisions=[]
    for i,row in enumerate(trace):
        t=row['time'];values=[row['current'],row['motor_speed'],row['gear_torque']];stamp=t;now=t;errors=[0.,0.,0.];brake=True;missing=False
        if case=='bounded_noise':
            errors=[.1,.05,.1];values=[v+e*math.sin(i*.7+j) for j,(v,e) in enumerate(zip(values,errors))]
        elif case=='dropout':missing=t>=.048
        elif case=='stale':now=t+.01
        elif case=='repeated':stamp=trace[0]['time']
        elif case=='uncertain':errors=[2.,2.,2.]
        elif case=='unconfirmed_brake':brake=False
        elif case=='common_mode_false_zero':values=[0.,0.,0.]
        elif case!='exact':raise ValueError('Declared replay case')
        observation=None if missing else guard.Observation(stamp,*values,*errors)
        state,result=guard.update(p,state,time=now,observation=observation,brake_confirmed=brake)
        actual_quiet=abs(row['current'])<1 and abs(row['motor_speed'])<1 and abs(row['gear_torque'])<1
        if result['allow_disconnect']:
            if first is None:first=t
            if not actual_quiet:unsafe.append(t)
        decisions.append(dict(time=t,**result,actual_quiet=actual_quiet))
    return dict(case=case,first_eligibility=first,unsafe_eligibility_times=unsafe,decisions=decisions)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);paths=(Path(__file__),Path(guard.__file__),Path(artifact_json.__file__),a.input);sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};trace=json.loads(a.input.read_text())['trace'];rows=[]
    for case in ('exact','bounded_noise','dropout','stale','repeated','uncertain','unconfirmed_brake','common_mode_false_zero'):
        row=replay(trace,case);rows.append(row);(a.output/f'{case}.json').write_text(artifact_json.dumps(row))
    checks=dict(exact_and_bounded_noise_qualify=all(r['first_eligibility'] is not None and not r['unsafe_eligibility_times'] for r in rows[:2]),observable_faults_refuse=all(r['first_eligibility'] is None for r in rows[2:7]),unobservable_common_mode_counterexample_retained=bool(rows[7]['unsafe_eligibility_times']),sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,cases=[{k:v for k,v in r.items() if k!='decisions'} for r in rows],source_manifest=sources,scope='Offline decision replay only; common-mode false-zero is an intentionally retained unsafe-permission counterexample, not a fault-detection success. Requires justified sensor error bounds and independent brake confirmation; no noisy closed-loop or hardware qualification.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
