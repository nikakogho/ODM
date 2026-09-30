"""Fault-response comparison without relabelling a failed retrieval as a pass."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from scripts import compare_n10_service as nominal

OUTCOMES={'no_release':'motion_inhibited_then_brake_hold','slow_release':'motion_inhibited_then_brake_hold','blocked_exhaust':'motor_support_retained'}
NUMERICAL=('completed','preload','current','energy','sources_unchanged','motor_stop','complete_samples')


def compare(a,b):
    for doc in (a,b):
        scenario=doc.get('scenario')
        if scenario not in OUTCOMES or doc.get('verified') is not True or doc.get('passed') is not False or doc.get('expected_response') is not True or doc.get('outcome')!=OUTCOMES[scenario]:raise ValueError('Verified non-nominal fault responses required')
        if doc['failure'] is not None or not all(doc['checks'][k] for k in NUMERICAL) or not np.isfinite(doc['duration_s']) or abs(doc['duration_s']-3.)>1e-12:raise ValueError('Complete numerical trace required')
        if len(doc['samples'])!=301 or not all(np.isfinite(r['time_s']) and abs(r['time_s']-.01*i)<1e-12 for i,r in enumerate(doc['samples'])):raise ValueError('Complete common-time observations required')
        if not doc['frames'] or not all(np.isfinite(r['energy_error_J']) and abs(r['energy_error_J'])<=1e-5 and np.isfinite(r['time_s']) for r in (*doc['frames'],*doc['samples'])):raise ValueError('Finite conserved trace required')
        last=doc['frames'][-1]
        if scenario in ('no_release','slow_release'):
            if doc['checks']['release_confirmed'] or not last['isolated'] or not np.isfinite(doc['peak_material_deviation_m']) or doc['peak_material_deviation_m']>=.005:raise ValueError('Missing physical motion inhibition/holding outcome')
        elif doc['checks']['holding_confirmed'] or last['isolated'] or abs(last['current_A'])<=1. or not doc['checks']['position'] or not doc['checks']['final_payload_speed']:raise ValueError('Motor support not retained as declared')
    for key in ('scenario','outcome','model','initial','travel_m','source_manifest'):
        if a[key]!=b[key]:raise ValueError('Same fault experiment required: '+key)
    if (a['tolerance'],b['tolerance'])!=(1e-7,1e-8):raise ValueError('Declared tolerance pair required')
    errors={};limits={**nominal.LIMITS,'reservoir_pressure_Pa':50.,'chamber_pressure_Pa':50.}
    for key in limits:
        values=[np.array([r['gas'][key] if key.endswith('_pressure_Pa') else r[key] for r in doc['samples']]) for doc in (a,b)]
        if not all(np.all(np.isfinite(x)) for x in values):raise ValueError('Finite observations required')
        errors[key]=float(np.max(abs(values[0]-values[1])))
    checks={k:v<=limits[k] for k,v in errors.items()}
    histories=[[(r['kind'],r['time_s']) for r in doc['frames'] if r['kind'] not in ('initial','interval') and not r['kind'].startswith('after_')] for doc in (a,b)]
    sequence=[r[0] for r in histories[0]]==[r[0] for r in histories[1]]
    time_error=max((abs(x[1]-y[1]) for x,y in zip(*histories)),default=0.) if sequence else None
    checks.update(event_sequence=sequence,event_times=sequence and time_error<=1e-4)
    return dict(passed=all(checks.values()),checks=checks,errors=errors,limits=limits,event_time_error_s=time_error,events_normal=histories[0],events_refined=histories[1],scenario=a['scenario'],outcome=a['outcome'],
        scope='Temporal agreement of a declared modeled fault response, not nominal mission success or hardware safety.')


def run(normal,refined,output):
    if output.exists():raise ValueError('Fresh comparison output required')
    a=json.loads(normal.read_bytes());b=json.loads(refined.read_bytes());report=compare(a,b);live={}
    if not any(Path(p).name=='variational_electrical.py' for p in a['source_manifest']):raise ValueError('Runtime source provenance required')
    for name,digest in a['source_manifest'].items():
        p=Path(name);p=p if p.is_absolute() else nominal.ROOT/p
        if not p.resolve().is_relative_to(nominal.ROOT):raise ValueError('Repository-owned source path required')
        live[name]=p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==digest
    report.update(source_files_current=live,inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (normal,refined)},comparison_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    report['passed'] &= all(live.values());output.mkdir(parents=True)
    (output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in report.items() if k not in ('source_files_current','inputs')},flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('normal',type=Path);p.add_argument('refined',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.normal,args.refined,args.output)['passed'] else 1)
