"""One unmodified extra nominal case for a matched sensitivity control."""
from hashlib import sha256
import argparse
import json
from pathlib import Path

from scripts import span_motion as nominal

ROOT = nominal.ROOT
STUDY = ROOT/'work/span-disturbance-v1'
PRIOR = ROOT/'work/span-motion-v1/summary.json'


def check(row, reference):
    comparison = nominal.baseline.pair(reference,row)
    checks = nominal.assess(row, dict(reference,dt_s=row['dt_s']))
    return dict(checks=checks,comparison=comparison,
                accepted=all(checks.values()) and comparison['agreement'])


def inputs():
    hashes, control, settings, _ = nominal.checked_sources()
    previous = json.loads(PRIOR.read_bytes())
    if not previous['retain_for_modelling'] or not previous['sources_unchanged'] or previous['hashes'] != hashes:
        raise ValueError('Nominal grid changed')
    kg,dt = json.loads((STUDY/'control.json').read_bytes())['extra_nominal_kg_dt_s']
    prior, = [r for r in previous['rows'] if r['kg']==kg and r['dt_s']==2*dt]
    paths = [Path(__file__),STUDY/'control.json',PRIOR]
    return ({p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths},
            prior,(kg,dt,control['summary']['row_audit']['local_tips_m'],settings[kg]))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--traces',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    before,prior,job = inputs()
    if args.output.exists() or (args.traces/'110kg-0.25ms.json').exists():
        p.error('Fresh output and trace required')
    row = nominal.run_case((*job,args.traces))
    data = dict(row=row, hashes=before, sources_unchanged=before==inputs()[0], **check(row, prior))
    with args.output.open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(data,indent=2,allow_nan=False),file=out)
    print(data['accepted'],data['checks'],data['comparison'])
