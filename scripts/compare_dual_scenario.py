"""Matched complete dual-scenario half-step check, including unequal lines."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


def compare(a,b):
    for r in (a,b):
        if not r.get('completed_horizon') or not r.get('sources_unchanged'):raise ValueError('Complete source-frozen scenarios')
    if a['source_manifest']!=b['source_manifest']:raise ValueError('Matching solver sources')
    docs=[dict(r['input_document']) for r in (a,b)];dt=[d.pop('dt') for d in docs]
    if docs[0]!=docs[1] or abs(dt[0]-2*dt[1])>1e-15 or a['energy_reference']!=b['energy_reference']:raise ValueError('Only exact timestep halving may differ')
    states=[r['final_state'] for r in (a,b)];drives=[s['hybrid']['drive'] for s in states]
    if abs(drives[0]['time']-drives[1]['time'])>1e-12:raise ValueError('Equal horizon')
    errors={k:float(np.max(abs(np.asarray(drives[0][k])-np.asarray(drives[1][k])))) for k in ('q','v','circuit','friction_heat')}
    errors['environment_heat']=abs(drives[0]['environment_heat']-drives[1]['environment_heat'])
    errors['projection_work']=abs(states[0]['hybrid']['projection_work']-states[1]['hybrid']['projection_work'])
    errors['fracture_heat']=max(abs(x['fracture_heat']-y['fracture_heat']) for x,y in zip(states[0]['attachments'],states[1]['attachments']))
    topology=states[0]['hybrid']['modes']==states[1]['hybrid']['modes'];event=0.;anchor=0.
    for x,y in zip(states[0]['attachments'],states[1]['attachments']):
        topology &= all(x[k]==y[k] for k in ('crossed','failed')) and (x['anchor'] is None)==(y['anchor'] is None)
        topology &= [e['kind'] for e in x['events']]==[e['kind'] for e in y['events']]
        event=max(event,max((abs(p['time']-q['time']) for p,q in zip(x['events'],y['events'])),default=0.))
        if x['anchor'] is not None and y['anchor'] is not None:anchor=max(anchor,float(np.max(abs(np.asarray(x['anchor'])-np.asarray(y['anchor'])))))
    errors.update(event_time=event,anchor=anchor)
    limits=dict(q=1e-6,v=1e-5,circuit=1e-5,friction_heat=1e-6,environment_heat=1e-6,projection_work=1e-6,fracture_heat=1e-6,event_time=1e-7,anchor=1e-6)
    return dict(passed=bool(topology and all(errors[k]<=v for k,v in limits.items()) and max(a['max_energy_error'],b['max_energy_error'])<=1e-5),topology_matches=bool(topology),errors=errors,limits=limits,scope=__doc__+' Not spatial convergence or full duty.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('half',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=compare(json.loads(a.baseline.read_text()),json.loads(a.half.read_text()));result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (a.baseline,a.half)}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
