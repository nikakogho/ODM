"""Source-bound fixed gates for the short dual launch campaign."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


def compare(a,b):
    for row in (a,b):
        if not row['completed_horizon'] or not row['sources_unchanged']:raise ValueError('Complete source-frozen runs')
    for key in ('model','receivers','commands','duration','source_manifest','energy_reference','case'):
        if a[key]!=b[key]:raise ValueError('Identical model, commands and source contract')
    if b['outer_dt']!=a['outer_dt']/2:raise ValueError('Half interval required')
    states=[row['final_state'] for row in (a,b)];drives=[s['hybrid']['drive'] for s in states];errors={}
    for key in ('q','v','circuit','friction_heat'):
        x,y=[np.asarray(d[key]) for d in drives]
        if x.shape!=y.shape or not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):raise ValueError('Matched finite state dimensions')
        errors[key]=float(np.max(abs(x-y)))
    errors['environment_heat']=abs(drives[0]['environment_heat']-drives[1]['environment_heat']);errors['projection_work']=abs(states[0]['hybrid']['projection_work']-states[1]['hybrid']['projection_work']);errors['event_time']=0.;topology=states[0]['hybrid']['modes']==states[1]['hybrid']['modes'];errors['anchor']=0.
    for first,second in zip(states[0]['attachments'],states[1]['attachments']):
        topology&=all(first[k]==second[k] for k in ('crossed','failed')) and [e['kind'] for e in first['events']]==[e['kind'] for e in second['events']] and (first['anchor'] is None)==(second['anchor'] is None)
        if first['anchor'] is not None and second['anchor'] is not None:errors['anchor']=max(errors['anchor'],float(np.max(abs(np.array(first['anchor'])-second['anchor']))))
        errors['event_time']=max(errors['event_time'],max((abs(x['time']-y['time']) for x,y in zip(first['events'],second['events'])),default=0.))
    limits=dict(q=1e-6,v=1e-5,circuit=1e-5,friction_heat=1e-6,environment_heat=1e-6,projection_work=1e-6,event_time=1e-7,anchor=1e-6)
    return dict(passed=topology and all(np.isfinite(errors[k]) and errors[k]<v for k,v in limits.items()) and max(a['max_energy_error'],b['max_energy_error'])<1e-6,errors=errors,limits=limits)


def campaign(rows):
    if set(rows)!={'capture','half','miss','weak','isolation','miss-half','weak-half','isolation-half'}:raise ValueError('Complete eight-run campaign')
    result=compare(rows['capture'],rows['half']);checks={};expected={'capture':[['capture'],['capture']],'miss':[['capture'],['miss']],'weak':[['capture'],['capture','receiver_failure']],'isolation':[['capture'],['capture']]}
    for key,events in expected.items():
        r=rows[key]
        for field in ('model','source_manifest','duration','energy_reference'):
            if r[field]!=rows['capture'][field]:raise ValueError('Campaign common physics changed')
        checks[key]=r['completed_horizon'] and r['sources_unchanged'] and r['max_energy_error']<1e-6 and [[e['kind'] for e in a['events']] for a in r['final_state']['attachments']]==events
    isolated=rows['isolation']['final_state']['hybrid']['drive'];normal=rows['capture']['final_state']['hybrid']['drive'];checks['isolation_flag']=isolated['isolated'] is True;checks['both_currents_respond']=all(abs(isolated['circuit'][i]-normal['circuit'][i])>1e-6 for i in (0,1))
    refinements={key:compare(rows[key],rows[key+'-half']) for key in ('miss','weak','isolation')}
    result.update(case_checks=checks,fault_refinements=refinements,passed=result['passed'] and all(checks.values()) and all(r['passed'] for r in refinements.values()),scope='Short 40 ms zero-gravity soft-cable dual fixture only');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    paths={key:Path('work')/f'r26-dual-launch-{key}-v1'/'summary.json' for key in ('capture','half','miss','weak','isolation','miss-half','weak-half','isolation-half')};result=campaign({k:json.loads(p.read_text()) for k,p in paths.items()});result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths.values()};result['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
