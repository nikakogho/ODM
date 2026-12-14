"""Recheck leg and hand interactions with four wrist and hand assumptions."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import hip_cases as cases, hand_replay as hand

ROOT, JS = cases.ROOT, Path(__file__).with_suffix('.js')
MODES = ('original','originalTurn','midpoint','midpointTurn')


def hashes():
    names = ('scripts/thigh_hand.js','scripts/thigh_hand.py','scripts/hand_replay.py','desk/hand.js',
             'scripts/shoulder_map.js','project/hip-cases.json')
    return {**cases.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def batch(frames):
    job = subprocess.run(['node',str(JS)],input=json.dumps(frames,allow_nan=False),text=True,
                         capture_output=True,check=True,timeout=240)
    return json.loads(job.stdout)


def summary(rows):
    out = dict(n=len(rows),flagged=sum(r['flagged'] for r in rows))
    for level in ('original','lowest'):
        hits = out[level] = {}
        for k in MODES:
            v = [r[level][k] for r in rows]
            hits[k] = dict(total=sum(map(bool,v)),pairs=dict(sorted(Counter(x for group in v for x in group).items())),
                           flagged=sum(r['flagged'] and bool(r[level][k]) for r in rows))
    checked = [r for r in rows if r['checks']]
    out['rechecked'] = len(checked)
    for level in ('lower','lowest'):
        groups = [[c[level][k] for c in r['checks'] for k in MODES] for r in checked]
        if any(len(v)!=64 for v in groups):
            raise ValueError('Incomplete wrist comparison')
        consistent = [set.intersection(*(set(v) for v in group)) for group in groups]
        out[level+'Stress'] = dict(every=sum(map(all,groups)),some=sum(map(any,groups)),
            samePair=dict(sorted(Counter(x for s in consistent for x in s).items())),
            allOriginalWrist=sum(all(c[level]['original'] for c in r['checks']) for r in checked),
            everyByMode={k:sum(all(c[level][k] for c in r['checks']) for r in checked) for k in MODES})
    return out


def report():
    before = hashes()
    poses = cases.frames()
    samples = [r for r in hand.inputs() if r.get('scheduled')]
    for v,r in zip(poses,samples,strict=True):
        if v['poses']['waist']!=r['pose'] or v['clip']!=r['clip']:
            raise ValueError('Clock mismatch')
        v.update(arms=r['arms'],hands=r['hands'],flagged=r['flagged'])
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = pool.map(batch,[poses[i:i+48] for i in range(0,len(poses),48)])
        rows = [r for group in results for r in group]
    out = dict(sources=before,pooled=summary(rows),byClip={k:summary([r for r in rows if r['clip']==k])
               for k in sorted({r['clip'] for r in rows})})
    control = json.loads((ROOT/'project/hip-cases.json').read_bytes())['pooled']['pairs']
    expected = {k:v['base'] for k,v in control.items() if k.endswith((' hand',' thumb'))}
    if len(rows)!=8606 or out['pooled']['original']['original']['pairs']!=expected:
        raise ValueError('Changed hand sample')
    if hashes()!=before:
        raise ValueError('Changed sources')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
