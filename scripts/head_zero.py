"""Keep rotations fixed and compare alternative origins for measured translation."""
from concurrent.futures import ThreadPoolExecutor
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import numpy as np
from scripts import head_shift as shift

ROOT, JS = shift.ROOT, Path(__file__).with_suffix('.js')
KEYS = ('other','midway','own')


def hashes():
    names = ('scripts/head_zero.js','scripts/head_zero.py','project/head-shift.json')
    return {**shift.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def centred(frames):
    clips = sorted({r['clip'] for r in frames})
    means = {c:np.mean([r['shift'] for r in frames if r['clip']==c],axis=0) for c in clips}
    return [dict(clip=r['clip'],rotation=r['rotation'],
                 deltas=[(r['shift']-x*means[r['clip']]).tolist() for x in (0,.5,1)]) for r in frames]


def call(payload):
    job = subprocess.run(['node',str(JS)],input=json.dumps(payload,allow_nan=False),text=True,
                         capture_output=True,check=True,timeout=300)
    return json.loads(job.stdout)


def counts(rows):
    result = {}
    for i,key in enumerate(KEYS):
        result[key] = shift.tally([r[i] for r in rows])
        result[key]['added'] = sum(r[i]['long'] and not r[0]['long'] for r in rows)
        result[key]['cleared'] = sum(r[0]['long'] and not r[i]['long'] for r in rows)
    for flag in ('long','torso','gap','alone'):
        result[flag+'All'] = sum(all(v[flag] for v in r) for r in rows)
        result[flag+'Any'] = sum(any(v[flag] for v in r) for r in rows)
    return result


def report():
    before = hashes()
    old = json.loads((ROOT/'project/head-shift.json').read_bytes())
    frames, builds = centred(shift.frames()), shift.groups()
    out = dict(sources=before,times=len(frames))
    with ThreadPoolExecutor(max_workers=5) as pool:
        for group,tasks in builds.items():
            parts = list(pool.map(call,[dict(task=t,frames=frames) for t in tasks]))
            out[group] = {}
            for n in shift.shape.GRIDS:
                pairs = [(t['clip'],r) for p in parts for t,r in zip(frames,p[n],strict=True)]
                clips = {c:counts([r for k,r in pairs if c==k]) for c in sorted({k for k,_ in pairs})}
                for c,results in clips.items():
                    ref = old[group][n]['byClip'][c]['middle']
                    if any(ref[k]!=results['other'][k] for k in ('n','long','torso','gap','alone')):
                        raise ValueError('Replay control changed')
                out[group][n] = dict(pooled=counts([r for _,r in pairs]),byClip=clips)
    if before!=hashes():
        raise ValueError('Changed sources')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
