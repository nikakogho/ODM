"""Fixed gates for supported hold and under-capacity interval refinement."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np


def compare(coarse,fine,hold):
    for row in (coarse,fine,hold):
        if not row['completed_horizon'] or not row['sources_unchanged']:raise ValueError('Completed source-frozen runs required')
    for key in ('model','environment','initial_state','duration','source_manifest','energy_reference'):
        if not coarse[key]==fine[key]==hold[key]:raise ValueError('Matched physical fixture and sources')
    if fine['outer_dt']!=coarse['outer_dt']/2 or fine['capacity']!=coarse['capacity'] or hold['capacity']<=coarse['capacity']:raise ValueError('Halved interval and separate adequate hold capacity')
    states=[row['final_state']['drive'] for row in (coarse,fine,hold)];initial=hold['initial_state']['drive'];errors={key:float(np.max(abs(np.asarray(states[0][key])-states[1][key]))) for key in ('q','v','circuit')}
    errors['brake_heat']=abs(states[0]['brake_heat']-states[1]['brake_heat']);errors['hold_q']=float(np.max(abs(np.asarray(states[2]['q'])-initial['q'])));errors['hold_v']=float(np.max(np.abs(states[2]['v'])))
    events=[row['final_state']['events'] for row in (coarse,fine)];topology=[(r['reason'],r['before'],r['after']) for r in events[0]]==[(r['reason'],r['before'],r['after']) for r in events[1]]
    errors['event_time']=max((abs(a['time']-b['time']) for a,b in zip(*events)),default=0.) if topology else None
    limits=dict(q=1e-6,v=1e-5,circuit=1e-5,brake_heat=1e-6,hold_q=1e-8,hold_v=1e-6,event_time=1e-7)
    slipped=all(s['brake_heat']>0 and s['q'][6]>initial['q'][6] for s in states[:2]);passed=slipped and topology and all(errors[k] is not None and errors[k]<bound for k,bound in limits.items()) and max(r['max_energy_error'] for r in (coarse,fine,hold))<1e-6
    return dict(passed=passed,errors=errors,limits=limits,undersized_slipped=slipped,scope='Short fixed-geometry full-weight reference; not useful retrieval or whole-system qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('paths',type=Path,nargs=3);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    result=compare(*[json.loads(p.read_text()) for p in a.paths]);result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in a.paths};result['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
