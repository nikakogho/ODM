"""Frozen configured lifecycle half-step gate; not spatial qualification."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


def compare(a,b):
    for row in (a,b):
        if not row.get('completed_horizon') or not row.get('sources_unchanged'):raise ValueError('Complete source-frozen runs required')
    if a['source_manifest']!=b['source_manifest']:raise ValueError('Matching solver sources')
    docs=[dict(row['input_document']) for row in (a,b)];scale=[doc.pop('dt_scale') for doc in docs]
    if docs[0]!=docs[1] or abs(scale[0]-2*scale[1])>1e-15:raise ValueError('Only exact half timestep scale may differ')
    states=[row['final_state'] for row in (a,b)];drives=[s['hybrid']['drive'] for s in states]
    if abs(drives[0]['time']-drives[1]['time'])>1e-10 or a['energy_reference']!=b['energy_reference']:raise ValueError('Same physical horizon and energy reference')
    errors={key:float(np.max(abs(np.asarray(drives[0][key])-np.asarray(drives[1][key])))) for key in ('q','v','circuit')}
    errors['ledgers']=max(abs(drives[0][k]-drives[1][k]) for k in ('clutch_heat','brake_heat','environment_heat'))
    errors['projection_work']=abs(states[0]['hybrid']['projection_work']-states[1]['hybrid']['projection_work'])
    errors['fracture_heat']=abs(states[0]['fracture_heat']-states[1]['fracture_heat'])
    errors['anchor']=0. if all(s['anchor'] is None for s in states) else float(np.max(abs(np.asarray(states[0]['anchor'])-np.asarray(states[1]['anchor'])))) if all(s['anchor'] is not None for s in states) else None
    events=[[event for event in s['events'] if event['kind']=='capture'] for s in states]
    errors['capture_time']=abs(events[0][0]['time']-events[1][0]['time']) if all(len(es)==1 for es in events) else None
    holds=[r['supervisor']['feedback']['hold_time'] for r in (a,b)]
    errors['controller_hold_time']=0. if holds==[None,None] else abs(holds[0]-holds[1]) if all(x is not None for x in holds) else None
    topology=all(states[0][key]==states[1][key] for key in ('crossed','failed')) and states[0]['hybrid']['modes']==states[1]['hybrid']['modes']
    limits=dict(q=1e-5,v=1e-4,circuit=1e-5,ledgers=1e-5,projection_work=1e-6,fracture_heat=1e-6,anchor=1e-6,capture_time=1e-6,controller_hold_time=.0011)
    passed=topology and all(errors[k] is not None and errors[k]<=v for k,v in limits.items()) and max(a['max_energy_error'],b['max_energy_error'])<=1e-5
    return dict(passed=passed,errors=errors,limits=limits,topology_matches=topology,scope=__doc__+' Controller hold equality does not establish whole-body or full-mechanism hold.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('refined',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=compare(json.loads(a.baseline.read_text()),json.loads(a.refined.read_text()));result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (a.baseline,a.refined)}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
