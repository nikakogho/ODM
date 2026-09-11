"""Fixed eight-run short articulated dual campaign gate."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


CASES=('capture','miss-second','weak-second','isolation')


def assess(rows):
    if set(rows)!={case+suffix for case in CASES for suffix in ('','-half')}:raise ValueError('All four cases and refinements required')
    manifests=[r['source_manifest'] for r in rows.values()]
    if any(m!=manifests[0] for m in manifests):raise ValueError('One source-frozen campaign')
    baseline=rows['capture']['input_document']
    for row in rows.values():
        for key in ('model','initial_state','duration'):
            if row['input_document'][key]!=baseline[key]:raise ValueError('Shared physical fixture across faults')
    results={}
    for case in CASES:
        a,b=rows[case],rows[case+'-half']
        for row in (a,b):
            if not row['completed_horizon'] or not row['sources_unchanged']:raise ValueError('Complete unchanged runs')
        docs=[dict(r['input_document']) for r in (a,b)];steps=[doc.pop('dt') for doc in docs]
        if docs[0]!=docs[1] or abs(steps[0]-2*steps[1])>1e-15 or docs[0]['duration']!=.04:raise ValueError('Matched physical cases and exact refinement')
        states=[r['final_state'] for r in (a,b)];drive=[s['hybrid']['drive'] for s in states]
        errors={k:float(np.max(abs(np.asarray(drive[0][k])-np.asarray(drive[1][k])))) for k in ('q','v','circuit','friction_heat')}
        errors['environment_heat']=abs(drive[0]['environment_heat']-drive[1]['environment_heat'])
        errors['projection_work']=abs(states[0]['hybrid']['projection_work']-states[1]['hybrid']['projection_work'])
        errors['fracture_heat']=max(abs(x['fracture_heat']-y['fracture_heat']) for x,y in zip(states[0]['attachments'],states[1]['attachments']))
        event_error=0.;behavior=True
        for state in states:
            first,second=state['attachments']
            behavior &= first['anchor'] is not None and not first['failed']
            behavior &= second['anchor'] is None if case=='miss-second' else second['anchor'] is not None
            behavior &= second['failed']==(case=='weak-second')
            behavior &= state['hybrid']['drive']['isolated']==(case=='isolation')
            behavior &= abs(state['hybrid']['drive']['time']-.04)<1e-12
        for x,y in zip(states[0]['attachments'],states[1]['attachments']):
            if [e['kind'] for e in x['events']]!=[e['kind'] for e in y['events']]:behavior=False
            event_error=max(event_error,max((abs(p['time']-q['time']) for p,q in zip(x['events'],y['events'])),default=0.))
        behavior &= states[0]['hybrid']['modes']==states[1]['hybrid']['modes']
        errors['event_time']=event_error
        limits=dict(q=1e-6,v=1e-5,circuit=1e-5,friction_heat=1e-6,environment_heat=1e-6,projection_work=1e-6,fracture_heat=1e-6,event_time=1e-7)
        passed=bool(behavior and all(errors[k]<=v for k,v in limits.items()) and max(a['max_energy_error'],b['max_energy_error'])<=1e-5)
        results[case]=dict(passed=passed,behavior=bool(behavior),errors=errors,limits=limits)
    return dict(passed=all(r['passed'] for r in results.values()),cases=results,scope='40 ms, soft EA100 N, zero gravity, ideal receivers; not full retrieval or spatial qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    paths={case+suffix:a.root/(case+suffix)/'run/summary.json' for case in CASES for suffix in ('','-half')}
    result=assess({key:json.loads(path.read_text()) for key,path in paths.items()});result['inputs']={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in paths.values()}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
