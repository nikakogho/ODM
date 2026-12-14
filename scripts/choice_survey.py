"""Check all standing curves even for builds the earlier binary switch would skip."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
from scripts import choice_motion as motion

survey = motion.survey
JS = Path(__file__).with_suffix('.js')
MENUS = {'binary': (4, 0), 'three': (4, 2, 0), 'five': (4, 3, 2, 1, 0)}


def hashes():
    names = ('scripts/choice_survey.py', 'scripts/choice_survey.js', 'scripts/choice_motion.js',
             'scripts/choice_motion.py', 'desk/shoulder-blend.js', 'project/front-choice.json')
    return {**motion.choice.hashes(), **{n: sha256((survey.ROOT/n).read_bytes()).hexdigest() for n in names}}


def batch(records):
    profiles = [{k: r[k] for k in survey.coverage.rig.MM} for r in records]
    proc = subprocess.run(['node', str(JS)], input=json.dumps(profiles, allow_nan=False), text=True,
                          capture_output=True, timeout=240, check=True)
    rows = json.loads(proc.stdout)
    if len(rows) != len(profiles):
        raise ValueError('Incomplete selection')
    return rows


def select(row, menu):
    return next((i for i in menu if not row[i]), 4)


def summarize(rows):
    out = dict(n=len(rows))
    for n in motion.GRIDS:
        grid = out[n] = {}
        grid['byStep'] = [sum(r[n][i] for r in rows) for i in range(5)]
        grid['bothBlocked'] = sum(r[n][0] and r[n][4] for r in rows)
        grid['middleOnlyClear'] = sum(r[n][0] and r[n][4] and not all(r[n]) for r in rows)
        grid['nonmonotone'] = sum(r[n] != sorted(r[n]) for r in rows)
        for key, menu in MENUS.items():
            chosen = [select(r['28'], menu) for r in rows]
            grid[key] = dict(switches=sum(i != 4 for i in chosen),
                             conflicts=sum(r[n][i] for r, i in zip(rows, chosen, strict=True)),
                             reselect=sum(select(r[n], menu) != i for r, i in zip(rows, chosen, strict=True)))
    return out


def report():
    before = hashes()
    rig = survey.coverage.rig
    records = rig.survey()
    if rig.report(records) != json.loads((survey.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    with ThreadPoolExecutor(max_workers=5) as pool:
        groups = [records[i:i+250] for i in range(0, len(records), 250)]
        rows = [r for group in pool.map(batch, groups) for r in group]
    result = summarize(rows)
    old = json.loads((survey.PROJECT/'front-choice.json').read_bytes())
    for n in motion.GRIDS:
        g = result[n]
        if ((g['byStep'][4], g['byStep'][0]) != (old[n]['medium'], old[n]['two']) or
                g['binary'] != dict(switches=old['switched'], conflicts=old[n]['selected'],
                                    reselect=old[n]['changedChoice'])):
            raise ValueError('Changed reference counts')
    if before != hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before, **result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output path')
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(data, indent=2, allow_nan=False), file=dest)
