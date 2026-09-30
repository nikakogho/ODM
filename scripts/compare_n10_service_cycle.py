"""Paired actual-clock comparison for adaptive-transfer service cycles."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts import compare_n10_sink_service as common,n10_transfer_timing as timing
from scripts.n10_absolute_schedule import Schedule


def compare(a,b):
    for d in (a,b):
        if d['passed'] is not True or not all(d['checks'].values()) or d['failure'] is not None or d['terminal'] is not None:
            raise ValueError('Complete passing physical cycles required')
        p=Schedule(**d['profile']);raw=d['transfer'];t=timing.Transfer(p,raw['unload_at_s'],raw['isolated_at_s'],raw['allowance_s'])
        if raw['profile']!=d['profile'] or t.isolated_at_s is None or abs(d['start_s']-p.start_s)>1e-12 or abs(d['end_s']-t.completion)>1e-10:
            raise ValueError('Actual authorized phase/completion clocks required')
        if p.motion_duration_s!=1.5 or p.settle_s!=.9 or t.allowance_s!=1. or d['travel_m'] not in (-.4,.4):
            raise ValueError('Declared service profile required')
        times=np.array([r['time_s'] for r in d['samples']]);grid=p.start_s+np.arange(int(np.floor((d['end_s']-p.start_s+1e-10)/.01))+1)*.01
        if times.shape!=grid.shape or not np.all(np.isfinite(times)) or np.max(abs(times-grid))>1e-12:
            raise ValueError('Complete actual absolute-time samples required')
        rows=d['frames']+d['samples']
        if not rows or not all(np.isfinite(r['time_s']) and np.isfinite(r['energy_error_J']) for r in rows) or max(abs(r['energy_error_J']) for r in rows)>1e-5:
            raise ValueError('Finite physical energy-valid history required')
        if abs(d['frames'][-1]['time_s']-d['end_s'])>1e-10:raise ValueError('Actual final observation required')
    for key in ('model','prior','initial','profile','travel_m','source_manifest','parent_checkpoint_sha256','initial_thermal_offset_J','physical_energy_reference_J','cycle_index','initial_variant','controller_loss_fraction'):
        if a[key]!=b[key]:raise ValueError('Identical physical/controller experiment required: '+key)
    if (a['tolerance'],b['tolerance'])!=(1e-7,1e-8):raise ValueError('Declared normal/refined tolerance pair required')
    if a.get('controller','loss-inverse')!=b.get('controller','loss-inverse') or a.get('controller_parameters')!=b.get('controller_parameters'):
        raise ValueError('Identical controller policy and parameters required')
    if any(a.get(k,default)!=b.get(k,default) for k,default in (('mechanical_jacobian','finite'),('inactive_batch_s',.01))):raise ValueError('Identical numerical settings required for a temporal pair')
    if a.get('controller_acceleration_mass_kg')!=b.get('controller_acceleration_mass_kg'):raise ValueError('Identical inertial feedforward required')
    n=min(len(a['samples']),len(b['samples']));errors={};end_errors={}
    for key in common.LIMITS:
        x,y=common.values(a['samples'][:n],key),common.values(b['samples'][:n],key)
        if x.shape!=y.shape:raise ValueError('Identical observation dimensions required')
        errors[key]=float(np.max(abs(x-y)))
        end_errors[key]=float(np.max(abs(common.values(a['frames'][-1:],key)-common.values(b['frames'][-1:],key))))
    events=lambda d:[(r['kind'],r['time_s']) for r in d['frames'] if r['kind'] not in ('initial','reengaged','interval') and not r['kind'].startswith('after_')]
    x,y=events(a),events(b);same=[r[0] for r in x]==[r[0] for r in y]
    event_error=max((abs(r[1]-s[1]) for r,s in zip(x,y)),default=0.) if same else None
    phase_errors={key:abs(a['transfer'][key]-b['transfer'][key]) for key in ('unload_at_s','isolated_at_s')}
    checks={key:errors[key]<=limit and end_errors[key]<=limit for key,limit in common.LIMITS.items()}
    checks.update(event_sequence=same,event_time=same and event_error<=1e-4,phase_clocks=max(phase_errors.values())<=1e-4,
        end_clock=abs(a['end_s']-b['end_s'])<=1e-4,
        discrete_samples=all(r['modes']==s['modes'] and r['isolated']==s['isolated'] for r,s in zip(a['samples'][:n],b['samples'][:n])))
    memory_error=None
    bank_errors=None;bank_limits=None
    if a['model'].get('caliper_bank') is not None:
        count=a['model']['caliper_bank']['supply']['count']
        # Mass kg, energy J, opening fractions; each independent chamber keeps
        # its own x/v/export channels. No stowed-side or gas state is omitted.
        bank_limits=np.r_[[1e-8,.001,1e-8,.001,1e-5],np.tile([1e-8,.001,1e-6,1e-4,1e-8,.001,.001,.001],count),.001,np.tile([1e-5,1e-5,.001],count)]
        if a['model']['caliper_bank'].get('relief') is not None:bank_limits=np.r_[bank_limits,1e-5,1e-8,.001]
        if a['model']['caliper_bank'].get('walls') is not None:bank_limits=np.r_[bank_limits,.001,.001,.001]
        if a['model']['caliper_bank'].get('bodies') is not None:bank_limits=np.r_[bank_limits,np.full(count+1,.001)]
        x,y=[np.asarray([r['bank_state'] for r in d['samples'][:n]]+[d['frames'][-1]['bank_state']],dtype=float) for d in (a,b)]
        if x.shape!=y.shape or x.shape!=(n+1,len(bank_limits)) or not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):raise ValueError('Complete finite independent bank observations required')
        if any(r['bank_controls']!=s['bank_controls'] for r,s in zip(a['samples'][:n],b['samples'][:n])):raise ValueError('Identical per-caliper commands required')
        if any(r.get(k,'healthy')!=s.get(k,'healthy') for r,s in zip(a['samples'][:n],b['samples'][:n]) for k in ('bank_regulator_fault','bank_relief_fault')):raise ValueError('Identical bank fault histories required')
        bank_errors=np.max(abs(x-y),axis=0);checks['complete_bank_state']=bool(np.all(bank_errors<=bank_limits))
    if a.get('controller')=='integral':
        x,y=a['controller_samples'],b['controller_samples'];count=min(len(x),len(y))
        if count==0 or any(abs(r['time_s']-s['time_s'])>1e-12 for r,s in zip(x[:count],y[:count])):raise ValueError('Matching sampled controller clocks required')
        memory_error=max(abs(r['integral_N']-s['integral_N']) for r,s in zip(x[:count],y[:count]))
        checks['controller_memory']=memory_error<=.001
    return dict(passed=all(checks.values()),checks=checks,errors=errors,end_errors=end_errors,event_time_error_s=event_error,
        phase_time_errors_s=phase_errors,common_samples=n,controller_memory_error_N=memory_error,hardware_safe=False,
        bank_state_errors=None if bank_errors is None else bank_errors.tolist(),bank_state_limits=None if bank_limits is None else bank_limits.tolist(),
        scope='Temporal agreement of the same actual-state service-cycle experiment. A continuation pair shares its unchanged source-bound parent; it does not independently rerun that prefix.')


def run(normal,refined,output):
    if output.exists():raise ValueError('Fresh comparison output required')
    a,b=[json.loads(p.read_bytes()) for p in (normal,refined)];result=compare(a,b)
    live={}
    for name,digest in a['source_manifest'].items():
        path=Path(name);path=path if path.is_absolute() else common.common.ROOT/path
        if not path.resolve().is_relative_to(common.common.ROOT):raise ValueError('Repository-owned sources required')
        live[name]=path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest
    result.update(source_files_current=live,inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (normal,refined)},
        comparison_sources={str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,common.__file__,common.common.__file__,timing.__file__)})
    result['passed'] &= all(live.values());output.mkdir(parents=True)
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('source_files_current','inputs','comparison_sources')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('normal',type=Path);p.add_argument('refined',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(0 if run(a.normal,a.refined,a.output)['passed'] else 1)
