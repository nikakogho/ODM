"""Transport marker centroid changes to two assumed heights. Keep failed body controls visible."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess

import numpy as np
from scripts import head_holdout as motion, head_outline as outline

ROOT, JS = motion.ROOT, Path(__file__).with_suffix('.js')
shape = outline.shape
MODES = ('base','upper','middle','high')


def hashes():
    names = ('scripts/head_shift.js','scripts/head_shift.py','project/head-holdout.json','project/head-outline.json')
    return {**motion.hashes(), **outline.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def frames():
    tracks = motion.inputs()
    _, old = motion.head.samples()
    result = []
    for clip, (points, _) in tracks.items():
        other, = set(tracks)-{clip}
        training, spans = tracks[other]
        def profile(values):
            d = dict(zip(motion.head.HEAD, values.transpose(1,0,2), strict=True))
            return motion.head.head_frame(d), motion.head.lengths(d)
        ra, da = profile(training)
        rb, db = profile(points)
        ref = np.median(da,axis=0)
        fit = (abs(da/ref-1)<=.10).all(axis=1)
        test = (abs(db/ref-1)<=.10).all(axis=1)
        rotations = rb @ motion.head.torso.rotation(ra[fit]).T
        check = [(ok,r) for c,ok,r in old if c==clip]
        np.testing.assert_array_equal(test,[ok for ok,_ in check])
        np.testing.assert_allclose(rotations,[r for _,r in check],atol=1e-9,rtol=0)
        delta = (points.mean(axis=1)-training[fit].mean(axis=(0,1)))/np.median(spans[fit])
        result.extend(dict(clip=clip,rotation=r.tolist(),shift=d.tolist())
                      for r,d in zip(rotations[test],delta[test],strict=True))
    return result


def call(payload):
    job = subprocess.run(['node',str(JS)],input=json.dumps(payload,allow_nan=False),text=True,
                         capture_output=True,check=True,timeout=300)
    return json.loads(job.stdout)


def groups():
    tasks, held = shape.inputs()
    old = json.loads((ROOT/'project/head-outline.json').read_bytes())
    jobs = [dict(task=t, power=old['folds'][label]['power'])
            for label,(rows,_) in outline.groups(tasks,held).items() for t in rows]
    with ThreadPoolExecutor(max_workers=5) as pool:
        chunks = pool.map(call,[jobs[i:i+180] for i in range(0,len(jobs),180)])
        selection = [r for batch in chunks for r in batch]
    result = {key:[t for t,r in zip(tasks,selection,strict=True) if r[key]] for key in ('prior','changed')}
    if len(result['prior'])!=14 or len(result['changed'])!=old['28']['outline']['switch']:
        raise ValueError('Changed groups')
    # Repeat the existing group definitions, taking additional medians over exactly the same records.
    rig = shape.rig
    records = rig.survey()
    for t,r in zip(tasks,records,strict=True):
        if t['profile']!={k:r[k] for k in rig.MM}:
            raise ValueError('Survey ordering changed')
        r.update({k:t[k] for k in ('vertical','crown','breadth','length')})
    examples = []
    def add_group(rows):
        examples.append(dict(profile={k:median(r[k] for r in rows) for k in rig.MM},
                             **{k:median(r[k] for r in rows) for k in ('vertical','crown','breadth','length')}))
    band = rig.body_sizes.slice_by
    middle = band(records,'stature',40,60)
    waist = band(middle,'waist',40,60)
    add_group(middle)
    for lo,hi in ((0,25),(75,100)):
        outer = band(middle,'waist',lo,hi)
        for a,b in ((0,25),(75,100)):
            add_group(band(outer,'torso',a,b))
        add_group(band(waist,'thigh',lo,hi))
    for k in ('stature','mass'):
        for lo,hi in ((0,5),(95,100)):
            add_group(band(records,k,lo,hi))
    near = [r for r in records if rig.MASS_BAND[0]<=r['mass']<=rig.MASS_BAND[1]]
    for lo,hi in ((0,25),(75,100)):
        add_group(band(near,'proportion',lo,hi))
    ref = json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']
    if any(v['profile']!={k:r[k] for k in rig.MM} for v,r in zip(examples,ref,strict=True)):
        raise ValueError('Synthetic group mismatch')
    return dict(examples=examples,**result)


def tally(rows):
    return dict(n=len(rows),**{k:sum(r[k] for r in rows) for k in rows[0]})


def summarize(parts, times):
    def counts(rows):
        out = {key:tally([r[key] for r in rows]) for key in MODES}
        for key in ('middle','high'):
            out[key]['added'] = sum(r[key]['long'] and not r['base']['long'] for r in rows)
            out[key]['cleared'] = sum(not r[key]['long'] and r['base']['long'] for r in rows)
        out['both'] = sum(r['middle']['long'] and r['high']['long'] for r in rows)
        return out
    result = {}
    for n in shape.GRIDS:
        if any(len(p[n]['rows'])!=len(times) for p in parts):
            raise ValueError('Incomplete replay')
        clips = sorted(set(t['clip'] for t in times))
        paired = [(t['clip'],r) for p in parts for t,r in zip(times,p[n]['rows'],strict=True)]
        result[n] = dict(neutral=tally([p[n]['neutral'] for p in parts]), pooled=counts([r for _,r in paired]),
                         byClip={c:counts([r for k,r in paired if c==k]) for c in clips})
    return result


def report():
    before = hashes()
    times, builds = frames(), groups()
    out = dict(sources=before,times=len(times))
    with ThreadPoolExecutor(max_workers=5) as pool:
        for key, tasks in builds.items():
            parts = list(pool.map(call,[dict(task=t,frames=times) for t in tasks]))
            out[key] = summarize(parts,times)
    if hashes()!=before:
        raise ValueError('Changed inputs')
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
