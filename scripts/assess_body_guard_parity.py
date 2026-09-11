"""Pre-capture guard-on/off physical parity, not a post-capture control claim."""
import argparse,hashlib,json
from pathlib import Path


def assess(off,on,frames):
    for row in (off,on):
        if not row['completed_horizon'] or not row['sources_unchanged']:raise ValueError('Complete source-frozen runs')
    if off['source_manifest']!=on['source_manifest']:raise ValueError('Identical sources required')
    a=off['input_document'];b=on['input_document']
    if a['schema']!='rigid-lifecycle-v1' or b['schema']!='rigid-lifecycle-v2' or 'body_hold' not in b or {k:v for k,v in a.items() if k!='schema'}!={k:v for k,v in b.items() if k not in ('schema','body_hold')}:raise ValueError('Only explicit body guard may differ')
    if any(row['final_state']['crossed'] for row in (off,on)):raise ValueError('This gate is pre-capture only')
    checks=dict(final_state=off['final_state']==on['final_state'],supervisor=off['supervisor']==on['supervisor'],energy_reference=off['energy_reference']==on['energy_reference'],guard_actually_rejected=any(not r['hold_eligibility']['allow_hold'] for r in frames),no_hold=on['supervisor']['feedback']['hold_time'] is None)
    return dict(passed=all(checks.values()),checks=checks,scope='Pre-capture physical parity and actual body-motion rejection only; not post-capture or full-duty control qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('off',type=Path);p.add_argument('on',type=Path);p.add_argument('frames',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    paths=(a.off,a.on,a.frames);result=assess(*(json.loads(p.read_text()) for p in paths));result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};result['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
