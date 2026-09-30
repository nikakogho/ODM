"""Full-state versus exact-active-subspace comparison at identical physics."""
import argparse,hashlib,json
from pathlib import Path
from scripts import artifact_json
from work import n10_wall_charging_screen as screen


def compare(a,b,pa,pb):
    for key in ('parameters','charge_s','release_s','tolerances','maximum_steps_s'):
        if pa[key]!=pb[key]:raise ValueError('Identical physical/numerical comparison required: '+key)
    if 'final' not in a or 'final' not in b:raise ValueError('Complete runs required')
    if a['tolerance']!=b['tolerance'] or a['maximum_step_s']!=b['maximum_step_s']:raise ValueError('Same settings required for reduction parity')
    checks=screen.compare(a,b)
    checks['readiness']=a['ready_through_last_half_second']==b['ready_through_last_half_second']
    at,bt=a['first_sampled_ready_s'],b['first_sampled_ready_s']
    checks['readiness_clock']=(at is None and bt is None) or (at is not None and bt is not None and abs(at-bt)<=.01)
    return checks


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    directories=[Path('work/n10-arming-restricted-inlets-v1'),Path('work/n10-arming-active-subspace-v1')]
    files=[p/name for p in directories for name in ('protocol.json','1e-07.json')]
    pa,a,pb,b=[json.loads(p.read_bytes()) for p in files]
    checks=compare(a,b,pa,pb)
    # Runtime helper changes are intentional; all physical-law hashes must match.
    laws={k:v for k,v in pa['sources'].items() if k.replace('\\','/').startswith('scripts/')}
    checks['physical_laws_identical']=all(pb['sources'].get(k)==v for k,v in laws.items())
    checks['physical_laws_current']=all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==v for k,v in laws.items())
    result=dict(passed=all(checks.values()),checks=checks,inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),hardware_qualified=False,scope=__doc__)
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result['checks'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
