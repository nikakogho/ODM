"""Prospective common-clock service comparison; a failed mission cannot pass."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
LIMITS=dict(paid_length_m=1e-4,payload_down_m=1e-4,paid_speed_m_s=1e-3,payload_speed_m_s=1e-3,
    current_A=.1,bus_V=.01,ocv_V=.001,circuit_heat_J=.01,brake_heat_J=.01,clutch_heat_J=.01,
    drive_loss_heat_J=.01,thermal_energy_J=.01,thermal_export_J=.01,pilot_heat_J=.01,valve_fractions=1e-5)


def compare(a,b):
    for doc in (a,b):
        if doc['passed'] is not True or doc['failure'] is not None or not all(doc['checks'].values()) or not np.isfinite(doc['duration_s']) or abs(doc['duration_s']-3.)>1e-12:raise ValueError('Two completed passing service traces required')
        samples=doc['samples']
        if len(samples)!=301 or not all(np.isfinite(row['time_s']) for row in samples) or max(abs(row['time_s']-i*.01) for i,row in enumerate(samples))>1e-12:raise ValueError('Complete physical-time sample grid required')
        if not all(np.isfinite(row['energy_error_J']) and np.isfinite(row['time_s']) for row in (*samples,*doc['frames'])) or max(abs(row['energy_error_J']) for row in (*samples,*doc['frames']))>1e-5:raise ValueError('Cumulative energy gate failed')
    for key in ('model','initial','travel_m','source_manifest'):
        if a[key]!=b[key]:raise ValueError('Same physical experiment and frozen sources required: '+key)
    if (a['tolerance'],b['tolerance'])!=(1e-7,1e-8):raise ValueError('Declared normal/refined tolerances required')
    one=a['samples'];two=b['samples'];errors={}
    for key in LIMITS:
        values=np.array([row[key] for row in one]);other=np.array([row[key] for row in two])
        if not np.all(np.isfinite(values)) or not np.all(np.isfinite(other)):raise ValueError('Finite observations required')
        errors[key]=float(np.max(abs(values-other)))
    for key in ('reservoir_pressure_Pa','chamber_pressure_Pa'):
        values=np.array([row['gas'][key] for row in one]);other=np.array([row['gas'][key] for row in two])
        if not np.all(np.isfinite(values)) or not np.all(np.isfinite(other)):raise ValueError('Finite pressures required')
        errors[key]=float(np.max(abs(values-other)))
    limits={**LIMITS,'reservoir_pressure_Pa':50.,'chamber_pressure_Pa':50.}
    checks={k:errors[k]<=limits[k] for k in errors}
    events_a=[(row['kind'],row['time_s']) for row in a['frames'] if row['kind'] not in ('initial','interval') and not row['kind'].startswith('after_')]
    events_b=[(row['kind'],row['time_s']) for row in b['frames'] if row['kind'] not in ('initial','interval') and not row['kind'].startswith('after_')]
    same_events=[x[0] for x in events_a]==[x[0] for x in events_b]
    event_error=max((abs(x[1]-y[1]) for x,y in zip(events_a,events_b)),default=0.) if same_events else None
    checks['event_sequence']=same_events;checks['event_times']=same_events and event_error<=1e-4
    return dict(passed=all(checks.values()),checks=checks,errors=errors,limits=limits,event_time_error_s=event_error,events_normal=events_a,events_refined=events_b,
        scope='Same supported one-cell service case, declared output/time gates only; not spatial, sensor, free-wearer or physical qualification.')


def run(normal,refined,output):
    if output.exists():raise ValueError('Fresh output required')
    a=json.loads(normal.read_bytes());b=json.loads(refined.read_bytes());result=compare(a,b)
    if not any(Path(name).name=='variational_electrical.py' for name in a['source_manifest']):raise ValueError('Common physical runtime source provenance required')
    live={}
    for name,value in a['source_manifest'].items():
        path=Path(name);path=path if path.is_absolute() else ROOT/path
        if not path.resolve().is_relative_to(ROOT):raise ValueError('Repository-owned source path required')
        live[name]=path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==value
    result['source_files_current']=live;result['passed'] &= all(live.values())
    result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (normal,refined)}
    result['comparison_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('source_files_current','inputs')});return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('normal',type=Path);p.add_argument('refined',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.normal,args.refined,args.output)['passed'] else 1)
