"""Pair the frozen waist drawings on every complete timestamp outside the selection sample."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from scripts import belt_joint, fixed_between as between, shoulder_map

ROOT = between.ROOT
JS = Path(__file__).with_suffix('.js')
GRIDS = (28, 56)
PROFILES = [p['id'] for p in json.loads(between.PROFILES.read_bytes())['profiles']]


def hashes():
    return shoulder_map.hashes(JS, (*belt_joint.EXTRA, 'scripts/belt_joint.js', 'scripts/belt_between.py',
                                   'scripts/fixed_between.py', 'project/belt-joint.json'))


def run_case(index, frames):
    payload = dict(index=index, frames=[q for _, _, q in frames])
    task = subprocess.run(['node', str(JS)], text=True, input=json.dumps(payload, allow_nan=False),
                          capture_output=True, timeout=540, check=True)
    rows = json.loads(task.stdout)
    if len(rows) != len(frames):
        raise ValueError('Missing replay rows')
    return [(PROFILES[index], clip, frame, row) for (clip, frame, _), row in zip(frames, rows, strict=True)]


def summarize(rows):
    result = dict(n=len(rows))
    for j, n in enumerate(GRIDS):
        before, after = zip(*(values[j] for _, _, _, values in rows), strict=True)
        added = [set(b)-set(a) for a, b in zip(before, after, strict=True)]
        cleared = [set(a)-set(b) for a, b in zip(before, after, strict=True)]

        def counts(groups):
            return dict(total=sum(map(bool, groups)),
                        pairs=dict(sorted(Counter(k for group in groups for k in group).items())))

        result[str(n)] = dict(level=counts(before), curve=counts(after),
                              added=counts(added), cleared=counts(cleared))
    for k, name in enumerate(('level', 'curve')):
        result[name+'Agreement'] = dict(
            differentPairs=sum(set(v[0][k]) != set(v[1][k]) for _, _, _, v in rows),
            bothThigh=sum(all('L thigh' in mesh[k] for mesh in v) for _, _, _, v in rows))
    return result


def verify(row, old, height):
    if row['n'] != old['n']:
        raise ValueError('Changed selection clock')
    for n in map(str, GRIDS):
        for key, h in [('level', '0'), ('curve', str(height))]:
            prior = old[n][h]['body']
            if row[n][key] != {k: prior[k] for k in ('total', 'pairs')}:
                raise ValueError('Changed '+key+' waist crossings')
        for key in ('added', 'cleared'):
            if row[n][key] != dict(total=prior[key], pairs=prior[key+'Names']):
                raise ValueError('Changed paired comparison')


def report():
    before = hashes()
    schedule, original = between.replay.sample()
    counts, extra = between.samples()
    if len(original) != 662 or len(extra) != 7248 or len(PROFILES) != 13:
        raise ValueError('Changed input size')
    if len({(c, i) for c, i, _ in extra}) != len(extra) or any(i % 12 == 0 for _, i, _ in extra):
        raise ValueError('Repeated or scheduled timestamp')
    # Use a separate sentinel for sampled frames. Their second field was a pose group.
    frames = [(c, None, q) for c, _, q in original] + extra
    old = json.loads((ROOT/'project/belt-curve.json').read_bytes())
    height = json.loads((ROOT/'project/belt-joint.json').read_bytes())['height']
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = list(pool.map(lambda i: run_case(i, frames), range(len(PROFILES))))
    sampled = [r for part in parts for r in part if r[2] is None]
    unseen = [r for part in parts for r in part if r[2] is not None]
    control = summarize(sampled)
    verify(control, old['sampled'], height)
    groups = {}
    for scope, axis, keys in [('byBuild', 0, PROFILES), ('byClip', 1, counts)]:
        table = groups[scope] = {}
        for key in keys:
            verify(summarize([r for r in sampled if r[axis] == key]), old[scope][key], height)
            table[key] = summarize([r for r in unseen if r[axis] == key])
    if before != hashes():
        raise ValueError('Sources changed in flight')
    return dict(sources=before, height=height, schedule=schedule, counts=counts, sampled=control,
                between=summarize(unseen), **groups)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new destination')
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(data, indent=2, allow_nan=False), file=dest)
