"""Pair the right-step folds and belt intersections without exporting survey rows."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import rig_profiles as rig

ROOT = rig.PROJECT.parent
JS = Path(__file__).with_suffix('.js')
GRIDS = (28, 56, 112)
LAYOUTS = ('previous', 'level', 'curved')


def hashes():
    sources = ('scripts/panel_exception.js', 'scripts/panel_exception.py', 'scripts/rig_audit.js',
               'scripts/rig_profiles.py', 'scripts/fit_study.py', 'scripts/fit_forms.py',
               'desk/belt-curve.js', 'desk/waist-rims.js', 'desk/shoulder-shape.js',
               'desk/rig-bands.js', 'desk/rig-model.js', 'desk/rig-panels.js',
               'project/rig-poses.json', 'project/rig-profiles.json', 'project/current-survey.json',
               'project/belt-joint.json')
    return {key: sha256((ROOT / key).read_bytes()).hexdigest() for key in sources}


def batch(job):
    n, records = job
    profiles = [{k: row[k] for k in rig.MM} for row in records]
    proc = subprocess.run(['node', str(JS)], input=json.dumps(dict(n=n, profiles=profiles), allow_nan=False),
                          text=True, capture_output=True, timeout=240, check=True)
    rows = json.loads(proc.stdout)
    if len(rows) != len(records):
        raise ValueError('Incomplete batch')
    return rows


def events(rows, layout, flag):
    return {(i, part) for i, row in enumerate(rows) for part in row[layout][flag]}


def cases(pairs):
    return {i for i, _ in pairs}


def counts(pairs):
    return dict(drawings=len(cases(pairs)), byPanel=dict(sorted(Counter(p for _, p in pairs).items())))


def summarize(rows, layout):
    fold, belt, same, shared = (events(rows, layout, key) for key in ('fold', 'belt', 'samePanel', 'shared'))
    if same != fold & belt or not shared <= same:
        raise ValueError('Unmatched panel witness')
    return dict(fold=counts(fold), belt=counts(belt), both=len(cases(fold) & cases(belt)),
                samePanel=counts(same), sharedTriangleWitness=counts(shared))


def change(rows, before, after):
    out = {}
    for key in ('fold', 'belt'):
        a, b = (events(rows, layout, key) for layout in (before, after))
        out[key] = dict(added=len(cases(b) - cases(a)), cleared=len(cases(a) - cases(b)),
                        addedPairs=len(b - a), clearedPairs=len(a - b))
    return out


def reduce_grid(rows):
    result = {name: summarize(rows, name) for name in LAYOUTS}
    result['previousToLevel'] = change(rows, 'previous', 'level')
    result['levelToCurved'] = change(rows, 'level', 'curved')
    return result


def persistence(groups, layout):
    result = {}
    for key in ('fold', 'belt', 'samePanel', 'shared'):
        sets = [events(rows, layout, key) for rows in groups]
        common, union = set.intersection(*sets), set.union(*sets)
        result[key] = dict(allGrids=counts(common), anyGrid=counts(union))
    return result


def verify(summary, prior, size):
    fold = prior['issues']['fold']
    if (size != prior['n'] or summary['curved']['belt']['drawings'] != prior['panelBelt']
            or summary['curved']['fold']['drawings'] != fold['total']
            or summary['previous']['fold']['drawings'] != fold['total'] - fold['added'] + fold['cleared']
            or summary['levelToCurved']['fold']['addedPairs'] or summary['levelToCurved']['fold']['clearedPairs']):
        raise ValueError('Right-step controls changed')


def report():
    sources = hashes()
    prior = json.loads((rig.PROJECT / 'current-survey.json').read_bytes())
    records = rig.survey()
    if (rig.report(records) != json.loads((rig.PROJECT / 'rig-profiles.json').read_bytes())
            or prior['revision'] != rig.fit_study.REVISION):
        raise ValueError('Changed dimensions or survey')
    grids, groups = {}, []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for n in GRIDS:
            batches = [(n, records[i:i+480]) for i in range(0, len(records), 480)]
            rows = [r for chunk in pool.map(batch, batches) for r in chunk]
            groups.append(rows)
            grids[str(n)] = reduce_grid(rows)
            if str(n) in prior:
                verify(grids[str(n)], prior[str(n)]['rightStep'], len(rows))
    if hashes() != sources:
        raise ValueError('Source changed during comparison')
    return dict(pose='right-step', n=len(records), revision=prior['revision'], grids=grids,
                persistence={name: persistence(groups, name) for name in LAYOUTS}, sources=sources)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh output path')
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as handle:
        print(json.dumps(data, indent=2, allow_nan=False), file=handle)
