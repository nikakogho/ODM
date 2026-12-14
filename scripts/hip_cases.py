"""Which surface pairs survive 16 variants on the 37 existing lower-band conflicts?"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess

from scripts import hip_replay as replay, thigh_turn as turn

ROOT, JS = replay.ROOT, Path(__file__).with_suffix('.js')
hip = replay.hip


def hashes():
    names = ('scripts/hip_cases.js','scripts/hip_cases.py','project/hip-replay.json','project/thigh-turn.json')
    return {**replay.hashes(), **turn.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def frames():
    data = hip.inputs()
    source = replay.frames()
    result = []
    for clip,(test,counts) in data.items():
        other, = set(data)-{clip}
        fits = {s:hip.centres(data[other][0],s) for s in hip.SIDES}
        turns = {}
        for k in hip.METHODS:
            values = []
            for side in hip.SIDES:
                base = hip.origin(test,side,k,fits[side])
                _,angle,strength = turn.angles(test,side,base)
                values.append((angle*strength).tolist())
            turns[k] = list(zip(*values,strict=True))
        poses = [v for c,v in source if c==clip]
        if len(poses)!=counts['kept']:
            raise ValueError('Clock changed')
        result.extend(dict(poses=v,turns={k:r[i] for k,r in turns.items()},clip=clip) for i,v in enumerate(poses))
    return result


def batch(items):
    job = subprocess.run(['node',str(JS)],input=json.dumps(items,allow_nan=False),text=True,
                         capture_output=True,check=True,timeout=180)
    return json.loads(job.stdout)


def counts(rows):
    pairs = Counter()
    totals = Counter()
    for row in rows:
        cases = row['checks']
        if len(cases)!=16:
            raise ValueError('Missing comparisons')
        base = set(row['control']['hits'])
        still = base.intersection(*(set(c['lower']['hits']) for c in cases))
        clear = all(not c['lower']['thighs'] for c in cases)
        moved = set.union(*(set(c['lowest']['hits']) for c in cases))
        for hit in base:
            pairs[hit,'base'] += 1
            if hit in still:
                pairs[hit,'persistent'] += 1
                if clear:
                    pairs[hit,'persistentClearThighs'] += 1
                    if not moved:
                        pairs[hit,'clearedAtLowest'] += 1
        for name,flag in [('anyPersistent',bool(still)),('thighsApart',clear),
                          ('persistentClearThighs',bool(still) and clear),
                          ('clearedAtLowest',bool(still) and clear and not moved),
                          ('newAtLowest',bool(moved-base))]:
            totals[name] += int(flag)
    return dict(n=len(rows),**totals,pairs={hit:{key:pairs[hit,key] for key in
        ('base','persistent','persistentClearThighs','clearedAtLowest')} for hit in sorted({h for h,_ in pairs})})


def report():
    before = hashes()
    f = frames()
    old = json.loads((ROOT/'project/hip-replay.json').read_bytes())['28']
    with ThreadPoolExecutor(max_workers=4) as pool:
        batches = pool.map(batch,[f[i:i+60] for i in range(0,len(f),60)])
        rows = [r for group in batches for r in group]
    clips = {c:counts([r for r in rows if r['clip']==c]) for c in old['byClip']}
    for k,v in clips.items():
        if v['n']!=old['byClip'][k]['waist']['lower']['any']:
            raise ValueError('Changed baseline')
    if hashes()!=before:
        raise ValueError('Changed sources')
    return dict(sources=before,pooled=counts(rows),byClip=clips)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
