"""Compare shoulder settings on the fixed sample. Only changed builds need replay for paired differences."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import front_choice as choice, hand_replay, shoulder_map

survey = choice.survey
JS = Path(__file__).with_suffix('.js')
LAYOUTS = ('long', 'short', 'three', 'five')
MODES = ('original', 'midpoint')
GRIDS = ('28', '56')


def hashes():
    return {**choice.hashes(), **shoulder_map.hashes(JS, ('scripts/choice_motion.py', 'project/front-choice.json',
            'desk/shoulder-blend.js', 'scripts/front_joint.py', 'project/front-joint.json'))}


def selected():
    rig = survey.coverage.rig
    records = rig.survey()
    if rig.report(records) != json.loads((survey.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey input')
    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = [records[i:i+300] for i in range(0, len(records), 300)]
        results = [r for group in pool.map(choice.batch, groups) for r in group]
    changed = [({k: p[k] for k in rig.MM}, row)
               for p, row in zip(records, results, strict=True) if row['pick'] == 'two']
    old = json.loads((survey.PROJECT/'front-choice.json').read_bytes())
    if (len(records), len(changed)) != (old['n'], old['switched']):
        raise ValueError('Changed standing choices')
    for n in GRIDS:
        moving = choice.changes([v for _, r in changed for k, v in r[n].items() if k != 'stand'])
        if dict(n=16*len(records), **moving) != old[n]['moving']:
            raise ValueError('Prior motion sample did not reproduce')
    return [p for p, _ in changed]


def worker(profile, frames):
    task = subprocess.run(['node', str(JS)], input=json.dumps(dict(profile=profile, frames=frames), allow_nan=False),
                          text=True, capture_output=True, timeout=360, check=True)
    data = json.loads(task.stdout)
    if len(data['rows']) != len(frames):
        raise ValueError('Missing rows')
    for row in data['rows']:
        for n in GRIDS:
            if row[n].pop('binary') != row[n]['short']:
                raise ValueError('Binary setting changed')
    return data


def counts(groups):
    return dict(sorted(Counter(v for group in groups for v in group).items()))


def arm(name):
    return name.endswith((' arm', ' forearm', ' hand', ' thumb'))


def compare(before, after):
    added = [b-a for a, b in zip(before, after, strict=True)]
    cleared = [a-b for a, b in zip(before, after, strict=True)]
    return dict(**survey.combined.paired(list(map(bool, before)), list(map(bool, after))),
                addedPair=sum(map(bool, added)), clearedPair=sum(map(bool, cleared)),
                addedNames=counts(added), clearedNames=counts(cleared))


def summarize(rows):
    out = dict(n=len(rows))
    for n in GRIDS:
        grid = out[n] = {}
        for k in LAYOUTS:
            checks = [r[n][k]['checks'] for _, r in rows]
            entry = grid[k] = dict(checks=counts(checks))
            for mode in MODES:
                contacts = [r[n][k][mode] for _, r in rows]
                limbs = [{v for v in group if arm(v)} for group in contacts]
                head = [any(v.endswith((' / Head', ' / Neck')) for v in group) for group in contacts]
                item = dict(anyBody=sum(map(bool, contacts)), head=sum(head), limb=sum(map(bool, limbs)),
                            pairs=counts(contacts), times=len({i for (i, _), v in zip(rows, limbs, strict=True) if v}))
                for ref in ('long', 'short'):
                    before = [{v for v in r[n][ref][mode] if arm(v)} for _, r in rows]
                    item[ref] = compare(before, limbs)
                entry[mode] = item
    return out


def report():
    before = hashes()
    profiles = selected()
    schedule, poses = hand_replay.replay.sample()
    frames = [r for r in hand_replay.inputs() if r.get('scheduled')]
    if [(r['clip'], r['group'], r['pose']) for r in frames] != poses or len(frames) != 662:
        raise ValueError('Changed replay clock')
    payload = [(r['pose'], r['arms']) for r in frames]
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = list(pool.map(lambda p: worker(p, payload), profiles))
    rows = [(i, r) for part in parts for i, r in enumerate(part['rows'])]
    by_clip = {c: summarize([(i, r) for i, r in rows if frames[i]['clip'] == c]) for c in schedule}
    choices = {k: dict(sorted(Counter(str(p['settings'][k]) for p in parts).items())) for k in LAYOUTS}
    if before != hashes():
        raise ValueError('Inputs changed during replay')
    return dict(sources=before, schedule=schedule, builds=len(parts), choices=choices,
                sampled=summarize(rows), byClip=by_clip)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(data, indent=2, allow_nan=False), file=dest)
