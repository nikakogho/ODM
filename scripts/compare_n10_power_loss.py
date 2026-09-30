"""Numerical comparison of fault probes; never a physical safe-stop verdict."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts import compare_n10_service as common


def injection(doc):
    case=doc['case'];join=doc['fault_join']
    if case not in ('control','pilot_loss','inverter_loss','combined_loss') or not doc['injected'] or not np.isfinite(join['time_s']) or abs(join['time_s']-.8)>1e-12:
        raise ValueError('Actual declared fault join at 0.8 s required')
    expected=copy.deepcopy(join['before'])
    expected['drive']['pneumatic_control']['powered']=case not in ('pilot_loss','combined_loss')
    expected['drive']['inverter_state']['powered']=case not in ('inverter_loss','combined_loss')
    expected['drive']['inverter_state']['diode_sign']=0
    if expected!=join['after']:raise ValueError('Fault must preserve all continuous physical state')
    delay=doc.get('brake_trip_delay_s');trip=doc.get('brake_trip_join')
    if delay is None:
        if trip is not None:raise ValueError('Undeclared brake trip')
    else:
        if case!='inverter_loss' or delay not in (.02,.1) or trip is None or not np.isfinite(trip['time_s']) or abs(trip['time_s']-(.8+delay))>1e-12:
            raise ValueError('Declared actual delayed brake trip required')
        expected=copy.deepcopy(trip['before']);expected['drive']['pneumatic_control']['powered']=False
        if expected!=trip['after']:raise ValueError('Brake trip must preserve continuous physical state')


def compare(a,b):
    for d in (a,b):
        if d['completed'] is not True or d['failure'] is not None or d['terminal'] is not None or d['sources_unchanged'] is not True or d['complete_samples'] is not True:
            raise ValueError('Two complete frozen diagnostic runs required')
        injection(d)
        times=np.array([r['time_s'] for r in d['samples']]);grid=.4+np.arange(91)*.01
        if times.shape!=grid.shape or not np.all(np.isfinite(times)) or np.max(abs(times-grid))>1e-12:
            raise ValueError('Actual common 0.4-to-1.3 s observations required')
        rows=(*d['frames'],*d['samples'])
        if not all(np.isfinite(r['time_s']) and np.isfinite(r['energy_error_J']) for r in rows) or max(abs(r['energy_error_J']) for r in rows)>1e-5:
            raise ValueError('Finite clocks and cumulative energy gate required')
    for key in ('model','initial','case','checkpoint_sha256','source_manifest'):
        if a[key]!=b[key]:raise ValueError('Identical physical diagnostic and sources required: '+key)
    if a.get('brake_trip_delay_s')!=b.get('brake_trip_delay_s'):raise ValueError('Same trip delay required')
    if (a['tolerance'],b['tolerance'])!=(1e-7,1e-8):raise ValueError('Declared normal/refined tolerances required')
    limits={**common.LIMITS,'reservoir_pressure_Pa':50.,'chamber_pressure_Pa':50.};errors={}
    for key in limits:
        def values(doc):return np.array([(r['gas'] if key.endswith('_pressure_Pa') else r)[key] for r in doc['samples']])
        one,two=values(a),values(b)
        if one.shape!=two.shape or not np.all(np.isfinite(one)) or not np.all(np.isfinite(two)):raise ValueError('Matching finite output dimensions required')
        errors[key]=float(np.max(abs(one-two)))
    events=lambda d:[(r['kind'],r['time_s']) for r in d['frames'] if r['kind'] not in ('initial','interval') and not r['kind'].startswith('after_')]
    one,two=events(a),events(b);same=[r[0] for r in one]==[r[0] for r in two]
    event_error=max((abs(x[1]-y[1]) for x,y in zip(one,two)),default=0.) if same else None
    checks={k:errors[k]<=limits[k] for k in limits};checks.update(event_sequence=same,event_times=same and event_error<=1e-4)
    return dict(passed=all(checks.values()),checks=checks,errors=errors,limits=limits,event_time_error_s=event_error,
        scope='Temporal agreement of a bounded power-loss diagnostic. No safe-stop, hardware-duty or complete-mission claim.')


def run(normal,refined,output):
    if output.exists():raise ValueError('Fresh comparison output required')
    a,b=[json.loads(p.read_bytes()) for p in (normal,refined)];result=compare(a,b)
    if not any(Path(name).name=='variational_electrical.py' for name in a['source_manifest']):raise ValueError('Physical runtime provenance required')
    current={}
    for name,digest in a['source_manifest'].items():
        p=Path(name);p=p if p.is_absolute() else common.ROOT/p
        if not p.resolve().is_relative_to(common.ROOT):raise ValueError('Repository-owned sources required')
        current[name]=p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==digest
    result['passed'] &= all(current.values());result['source_files_current']=current
    result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (normal,refined)}
    result['comparison_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('source_files_current','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('normal',type=Path);p.add_argument('refined',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raise SystemExit(0 if run(a.normal,a.refined,a.output)['passed'] else 1)
