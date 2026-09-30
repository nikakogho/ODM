"""Time-refinement check for completed or terminal sink-service experiments.

Agreement on overvoltage is a verified counterexample, not a successful mission.
No interpolation between saved frames; compare actual common output clocks.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts import compare_n10_service as common
from scripts.n10_service_schedule import Schedule


LIMITS={**common.LIMITS,'reservoir_pressure_Pa':50.,'chamber_pressure_Pa':50.}


def values(rows,key):
    def value(r):
        if 'bank' not in r:return (r['gas'] if key.endswith('_pressure_Pa') else r)[key]
        if key=='reservoir_pressure_Pa':return [r['bank']['tank_pressure_Pa'],r['bank']['manifold_pressure_Pa']]
        if key=='chamber_pressure_Pa':return [c['chamber_pressure_Pa'] for c in r['bank']['calipers']]
        if key=='valve_fractions':
            n=len(r['bank']['calipers']);return np.asarray(r['bank_state'][6+8*n:6+11*n]).reshape(n,3)[:,:2]
        return r[key]
    result=np.asarray([value(r) for r in rows],dtype=float)
    if not np.all(np.isfinite(result)):raise ValueError('Finite physical observations required')
    return result


def compare(a,b):
    for d in (a,b):
        if d['failure'] is not None or d['checks']['sources_unchanged'] is not True or d['checks']['energy'] is not True:
            raise ValueError('Source-frozen energy-valid integration required')
        terminal=d['terminal']
        if terminal not in (None,'bus_overvoltage'):raise ValueError('Declared terminal kind required')
        if terminal is None and (d['passed'] is not True or not all(d['checks'].values())):
            raise ValueError('Nonterminal experiment must complete all mission gates')
        profile=Schedule(**d['profile'])
        if not np.isfinite(d['duration_s']) or not np.isfinite(d['requested_end_s']) or abs(d['requested_end_s']-profile.end)>1e-10 or profile.motion_duration_s!=1.5 or profile.settle_s not in (.4,.9) or d['travel_m']!=.4:
            raise ValueError('Declared sink experiment and complete requested duration required')
        if terminal is None and abs(d['duration_s']-profile.end)>1e-10:raise ValueError('Complete mission required')
        if terminal is not None and not 0<d['duration_s']<profile.end:raise ValueError('Interior terminal clock required')
        rows=d['frames']+d['samples']
        if not rows or not all(np.isfinite(r['time_s']) and np.isfinite(r['energy_error_J']) for r in rows) or max(abs(r['energy_error_J']) for r in rows)>1e-5:
            raise ValueError('Finite clocks and cumulative energy gate required')
        times=np.array([r['time_s'] for r in d['samples']]);grid=np.arange(int(np.floor((d['duration_s']+1e-10)/.01))+1)*.01
        if times.shape!=grid.shape or np.max(abs(times-grid))>1e-12:raise ValueError('Unbroken actual sample prefix required')
        if abs(d['frames'][-1]['time_s']-d['duration_s'])>1e-10 or (terminal is not None and d['frames'][-1]['kind']!=terminal):
            raise ValueError('Actual final/terminal observation required')
    for key in ('model','initial','condition','profile','travel_m','requested_end_s','source_manifest','initial_thermal_offset_J','terminal'):
        if a[key]!=b[key]:raise ValueError('Identical physical experiment and terminal kind required: '+key)
    if (a['tolerance'],b['tolerance'])!=(1e-7,1e-8):raise ValueError('Declared normal/refined tolerances required')
    n=min(len(a['samples']),len(b['samples']));errors={}
    for key in LIMITS:
        x,y=values(a['samples'][:n],key),values(b['samples'][:n],key)
        if x.shape!=y.shape:raise ValueError('Matching output shapes required')
        errors[key]=float(np.max(abs(x-y)))
    checks={k:errors[k]<=LIMITS[k] for k in LIMITS}
    terminal_errors={}
    if a['terminal'] is not None:
        for key in LIMITS:
            x,y=values(a['frames'][-1:],key),values(b['frames'][-1:],key)
            if x.shape!=y.shape:raise ValueError('Matching terminal output shapes required')
            terminal_errors[key]=float(np.max(abs(x-y)))
            checks['terminal_'+key]=terminal_errors[key]<=LIMITS[key]
    events=lambda d:[(r['kind'],r['time_s']) for r in d['frames'] if r['kind'] not in ('initial','interval') and not r['kind'].startswith('after_')]
    x,y=events(a),events(b);same=[r[0] for r in x]==[r[0] for r in y]
    event_error=max((abs(r[1]-s[1]) for r,s in zip(x,y)),default=0.) if same else None
    checks.update(event_sequence=same,event_times=same and event_error<=1e-4,end_clock=abs(a['duration_s']-b['duration_s'])<=1e-4)
    return dict(passed=all(checks.values()),checks=checks,errors=errors,terminal_errors=terminal_errors,
        event_time_error_s=event_error,common_samples=n,
        outcome='agreement_on_domain_failure' if a['terminal'] else 'agreement_on_supported_mission',
        hardware_safe=False,scope='Numerical agreement at actual common clocks and physical events. A terminal overvoltage remains mission failure; no real hardware qualification.')


def run(normal,refined,output):
    if output.exists():raise ValueError('Fresh output required')
    a,b=[json.loads(p.read_bytes()) for p in (normal,refined)];result=compare(a,b)
    if not any(Path(k).name=='variational_electrical.py' for k in a['source_manifest']):raise ValueError('Common runtime provenance required')
    live={}
    for name,digest in a['source_manifest'].items():
        path=Path(name);path=path if path.is_absolute() else common.ROOT/path
        if not path.resolve().is_relative_to(common.ROOT):raise ValueError('Repository-owned source path required')
        live[name]=path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest
    result.update(source_files_current=live,inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (normal,refined)},comparison_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    result['passed'] &= all(live.values())
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('source_files_current','inputs')});return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('normal',type=Path);p.add_argument('refined',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();raise SystemExit(0 if run(a.normal,a.refined,a.output)['passed'] else 1)
