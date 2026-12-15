"""Choose a single upper-panel scale from one pose and hold it through entry."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import statistics
import subprocess

from scripts import entry_panels as entry

ROOT, read, require = entry.ROOT, entry.read, entry.require
OUTPUT = 'project/stance-scale.json'
JS = 'scripts/stance_scale.js'
SCENES = ('upright', 'moving', 'combined')
EPS = 1e-8


def sources():
    require(entry.sources() == read(entry.OUTPUT)['sources'], 'Check original panel study')
    files = (entry.OUTPUT, entry.motion.OUTPUT, JS, 'scripts/stance_scale.py',
             'scripts/path_menu.js', 'scripts/fixed_targets.js', 'desk/rig-panels.js')
    return {key: sha256((ROOT/key).read_bytes()).hexdigest() for key in files}


def bounds(row):
    return row['lo']['ratio'], row['hi']['ratio']


def freeze(pose, upright, transfer):
    target = sum(bounds(pose))/2

    def error(row):
        return 100 * max(abs(ratio/target-1) for ratio in bounds(row))

    standing, moving = error(upright), error(transfer)
    return dict(scale=target, upright=standing, moving=moving, combined=max(standing, moving))


def compare(upright, run, control):
    first, all_frames = run['first'], run['all']
    a = freeze(upright, upright, all_frames)
    b = freeze(first, upright, all_frames)
    lo, hi = bounds(all_frames)
    require(lo <= bounds(first)[0] <= bounds(first)[1] <= hi, 'Missing initial pose')
    for key in ('moving', 'combined'):
        require(abs(a[key]-control[key]['standingChoice']) < EPS, 'Standing control changed')
        require(min(a[key], b[key]) >= control[key]['family']-EPS, 'Below hindsight minimum')
    require(b['upright'] >= a['upright']-EPS, 'Below upright minimum')
    delta = {k: b[k]-a[k] for k in SCENES}
    return dict(uprightChoice=a, startChoice=b, change=delta)


def summary(rows, key):
    a, b = ([r[k][key] for r in rows] for k in ('uprightChoice', 'startChoice'))
    change = [r['change'][key] for r in rows]
    return dict(worstUprightChoice=max(a), worstStartChoice=max(b),
                improved=sum(x < -EPS for x in change), worse=sum(x > EPS for x in change),
                tied=sum(abs(x) <= EPS for x in change), medianChange=statistics.median(change),
                minChange=min(change), maxChange=max(change))


def report():
    pin = sources()
    original = read(entry.OUTPUT)
    motion = read(entry.motion.OUTPUT)['runs']
    require(len(motion) == 4, 'Missing split or grid')
    payload = json.dumps([entry.orientations(r)[0] for r in motion], allow_nan=False)

    def collect(i):
        return json.loads(subprocess.check_output(['node', JS, str(i), '5'], input=payload,
                          cwd=ROOT, timeout=600, text=True))

    with ThreadPoolExecutor(max_workers=5) as pool:
        drawings = sorted([d for part in pool.map(collect, range(5)) for d in part], key=lambda d: d['id'])
    require(len(drawings) == 13, 'Missing drawing')
    for d, old in zip(drawings, original['drawings'], strict=True):
        require(d['id'] == old['id'], 'Drawing mismatch')
        for run, prior in zip(d['runs'], old['runs'], strict=True):
            run.update(compare(d['upright'], run, prior))

    cases = []
    for i, (r, old) in enumerate(zip(motion, original['cases'], strict=True)):
        require((r['layout'], r['dt']) == (old['layout'], old['dt']), 'Changed case order')
        rows = [d['runs'][i] for d in drawings]
        cases.append(dict(layout=r['layout'], dt=r['dt'], lowerKg=r['lowerKg'],
                          **{key: summary(rows, key) for key in SCENES}))
    checks = {}
    for label in ('prior', 'lower'):
        i, j = [k for k, c in enumerate(cases) if c['layout'] == label]
        pairs = [(r['runs'][i], r['runs'][j]) for r in drawings]
        checks[label] = dict(maxChange=max(abs(a[k][s]-b[k][s]) for a,b in pairs for s in SCENES
                                         for k in ('uprightChoice', 'startChoice', 'change')),
                             flips=sum((a['change'][s] < -EPS) != (b['change'][s] < -EPS)
                                       for a,b in pairs for s in SCENES))
    require(all(sha256((ROOT/k).read_bytes()).hexdigest() == v for k,v in pin.items()), 'Input changed')
    return dict(sources=pin, wearerKg=original['wearerKg'], gearKg=original['gearKg'],
                sampleMs=original['sampleMs'], cases=cases, grid=checks, drawings=drawings,
                fitVerified=None, materialStrain=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    text = json.dumps(report(), separators=(',', ':'), allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text + '\n')
