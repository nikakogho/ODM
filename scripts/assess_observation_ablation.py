"""Matched traction-observation ablation, not a geometry convergence check."""
import argparse,json,hashlib
from pathlib import Path


def assess(a,b):
    if not all(r.get('completed_horizon') and r.get('sources_unchanged') for r in (a,b)) or a['source_manifest']!=b['source_manifest']:raise ValueError('Complete matching-source runs')
    docs=[dict(r['input_document']) for r in (a,b)];observers=[d.pop('observer') for d in docs]
    if docs[0]!=docs[1] or set(observers)!={'elastic','constitutive'}:raise ValueError('Only named observation convention may differ')
    return dict(same_complete_physical_state=a['final_state']==b['final_state'],same_energy_reference=a['energy_reference']==b['energy_reference'],controller_hold_times=[r['supervisor']['feedback']['hold_time'] for r in (a,b)],final_quiet_since=[r['supervisor']['feedback']['quiet_since'] for r in (a,b)],observers=observers,scope=__doc__+' Agreement here does not make elastic and total traction generally interchangeable.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('first',type=Path);p.add_argument('second',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=assess(json.loads(a.first.read_text()),json.loads(a.second.read_text()));result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (a.first,a.second)}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
