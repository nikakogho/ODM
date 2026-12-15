"""Matched virtual chest side comparison on the 64 drawings in nine-depth-lower."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_depth_lower as prior

ROOT, read, require, pilot = prior.ROOT, prior.read, prior.require, prior.pilot
OUTPUT = 'project/nine-chest-dip.json'
JS = 'scripts/nine_chest_dip.js'
GRIDS = prior.GRIDS
METRICS = ('harness', 'equipment', 'combined', 'chestArm', 'fold', 'degenerate')


def sources():
    pins = prior.sources()
    require(pins == read(prior.OUTPUT)['sources'], 'Changed control inputs')
    for path in (prior.OUTPUT, JS, 'scripts/nine_chest_dip.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def evaluate(tasks, turns):
    def run(group):
        payload = json.dumps(dict(tasks=group, turns=turns), allow_nan=False)
        data = json.loads(subprocess.check_output(['node', JS], cwd=ROOT, input=payload,
                                                text=True, timeout=600))
        require(len(data) == len(group), 'Incomplete batch')
        return data

    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(run, [tasks[i:i+8] for i in range(0, len(tasks), 8)])
        return [row for group in groups for row in group]


def changes(a, b):
    return dict(before=len(a), after=len(b), added=len(b-a), removed=len(a-b))


def pairs(row, metric):
    if metric == 'combined':
        return set(row['harness']) | set(row['equipment'])
    if metric == 'chestArm':
        return set(row['harness']) & {'Chest / L arm', 'Chest / R arm'}
    return set(row[metric])


def compare(rows, indices):
    keys = [(i, j) for i in range(len(rows)) for j in indices]
    result = dict(n=len(keys), drawings=len(rows))
    for metric in METRICS:
        meshes = {g: [tuple(pairs(rows[i][g][j][k], metric) for k in ('before', 'after'))
                      for i, j in keys] for g in GRIDS}
        paired = list(zip(*meshes.values(), strict=True))
        meshes['either'] = [(a | c, b | d) for (a, b), (c, d) in paired]
        # Two meshes can both flag a scene for different reasons.
        meshes['both'] = [(a and c, b and d) for (a, b), (c, d) in paired]
        result[metric] = {}
        for g, values in meshes.items():
            def counts(name=None):
                return changes(*({key for key, v in zip(keys, values, strict=True)
                                  if (v[t] if name is None else name in v[t])} for t in range(2)))

            data = result[metric][g] = counts()
            data['drawings'] = changes(*({i for (i, _), v in zip(keys, values, strict=True)
                                          if v[t]} for t in range(2)))
            if g != 'both':
                names = sorted({name for pair in values for group in pair for name in group})
                data.update(newPair=sum(bool(b-a) for a, b in values),
                            lostPair=sum(bool(a-b) for a, b in values),
                            newOnFlagged=sum(bool(a and b-a) for a, b in values),
                            byName={name: counts(name) for name in names})
    return result


def control(data, lower, harness):
    require(data['n'] == lower['n'] == harness['n'], 'Changed scene count')
    for g in GRIDS:
        for metric, reference in [('harness', harness[g]), ('equipment', lower['equipment'][g])]:
            observed = data[metric][g]
            require(observed['before'] == reference['any']['lower'] and
                    {k: v['before'] for k, v in observed['byName'].items() if v['before']} ==
                    {k: v['lower'] for k, v in reference['byName'].items() if v['lower']},
                    'Changed '+metric+' pairs on mesh '+g)
    for metric in ('harness', 'equipment', 'combined'):
        for k in ('either', 'both'):
            ref, new = lower[metric][k], data[metric][k]
            require(ref['lower'] == new['before'] and ref['drawings']['lower'] ==
                    new['drawings']['before'], 'Changed '+metric+' counts')


def report():
    pin = sources()
    old, original = read(prior.OUTPUT), read(prior.band.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k: population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == 25 and len(selected) == 64 and len(population) == old['eligible']
            and old['seed'] == pilot.SEED, 'Changed sample')
    rows = evaluate(selected, turns)
    require(len(rows) == 64 and all(len(r[g]) == 27 for r in rows for g in GRIDS),
            'Incomplete sequence')
    require(Counter(str(r['depth']) for r in rows) == read(prior.fit.OUTPUT)['adjustedMmCounts'],
            'Changed equipment placement')
    result = {}
    for label, indices in prior.fit.GROUPS.items():
        archive = original[{'upright': 'standing', 'all': 'sequence'}.get(label, label)]
        result[label] = compare(rows, indices)
        control(result[label], old[label]['all'], archive['all'])
    require(pin == sources(), 'Changed inputs during replay')
    return dict(sources=pin, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                offsetMm=10, dips=[5.25, 10.5], controlsMatched=True,
                maxJoinError=max(r['joinError'] for r in rows),
                maxControlError=max(r['controlError'] for r in rows),
                maxShift=max(r['shift'] for r in rows),
                scope='Direct join, lower bands, original standing depth plus 10 mm. '
                      'Chest side dip and maximum axial shift in drawing units. '
                      'Standing, right step and 25 scheduled left turns.',
                metrics='Primary surfaces only. Fold checks chest self-crossings. '
                        'A degenerate chest mesh stops the comparison. Either unions pairs. '
                        'Both requires two flagged meshes, possibly for different pairs. '
                        'New and lost pairs count affected scenes, including previously flagged ones.',
                **result, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
