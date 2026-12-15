"""Locate upper-arm crossings at the chest in the 64 lower-band drawings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_depth_lower as prior

ROOT, read, require, pilot = prior.ROOT, prior.read, prior.require, prior.pilot
JS = 'scripts/nine_chest_arm.js'
OUTPUT = 'project/nine-chest-arm.json'
GRIDS = prior.GRIDS
SIDES = ('L', 'R')


def sources():
    pins = prior.sources()
    require(pins == read(prior.OUTPUT)['sources'], 'Changed lower-band study')
    for name in (prior.OUTPUT, JS, 'scripts/nine_chest_arm.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pins


def evaluate(tasks, turns):
    def run(group):
        payload = json.dumps(dict(tasks=group, turns=turns), allow_nan=False)
        rows = json.loads(subprocess.check_output(['node', JS], cwd=ROOT, input=payload,
                                                  text=True, timeout=480))
        require(len(rows) == len(group), 'Missing drawing')
        return rows

    with ThreadPoolExecutor(max_workers=8) as pool:
        groups = pool.map(run, [tasks[i:i+8] for i in range(0, len(tasks), 8)])
        return [row for group in groups for row in group]


def count(keys):
    return dict(sides=len(keys), scenes=len({(i, j) for i, j, _ in keys}),
                drawings=len({i for i, j, _ in keys}), L=sum(s == 'L' for _, _, s in keys),
                R=sum(s == 'R' for _, _, s in keys))


def section(rows, indices, apart, archived, baseline):
    keys = [(i, j) for i, r in enumerate(rows) for j in indices
            if not apart or all(not r[g][j]['thighs'] for g in GRIDS)]
    require(len(keys) == archived['n'] == baseline['n'], 'Changed scene count')
    named, flagged = {}, {}
    for g in GRIDS:
        frames = {(i, j): rows[i][g][j] for i, j in keys}
        flags = {f: sum(v['flags'][f] for v in frames.values()) for f in prior.band.prior.FIELDS}
        require(flags == archived[g]['lower'], 'Changed harness flags')
        flagged[g] = {k for k, v in frames.items() if v['flags']['any']}
        named[g] = {(i, j, side): info for (i, j), v in frames.items()
                    for side, info in v['arms'].items()}
    a, b = (set(named[g]) for g in GRIDS)
    either, common = a | b, a & b
    for g, hits in (('28', a), ('56', b), ('common', common)):
        for side in SIDES:
            old = archived[g]['byName'].get('Chest / '+side+' arm', {}).get('lower', 0)
            require(count(hits)[side] == old, 'Changed named arm crossings')
    total = set.union(*flagged.values())
    require(len(total) == baseline['combined']['either']['lower'] and
            len({i for i, j in total}) == baseline['combined']['either']['drawings']['lower'],
            'Changed prior combined results')
    out = dict(n=len(keys), harnessScenes=len(total), meshDisagreement=count(a ^ b))
    for g, hits in (('28', a), ('56', b), ('either', either), ('both', common)):
        grids = (g,) if g in GRIDS else GRIDS

        def test(k, field):
            return any(named[n][k][field] for n in grids if k in named[n])

        local = {k for k in hits if test(k, 'near')}
        agreed = {k for k in local if all(k in named[n] and named[n][k]['near'] for n in GRIDS)}
        band = {k for k in hits if test(k, 'band')}
        full = {k for k in hits if test(k, 'full')}
        above = {k for k in hits if test(k, 'above')}
        below = {k for k in hits if test(k, 'below')}
        out[g] = dict(count(hits), atColumns=count(local), clearAtColumns=count(hits-local),
                      atColumnsBothGrids=count(agreed), atBand=count(band),
                      aboveOnly=count(above-local-below), otherOutside=count(below-local),
                      noTrunkCrossing=count(hits-full))
    return out


def report():
    pin = sources()
    base, archive = read(prior.OUTPUT), read(prior.band.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k: population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == 25 and len(selected) == base['drawings'] == 64 and
            base['seed'] == pilot.SEED and len(population) == base['eligible'], 'Changed sample')
    rows = evaluate(selected, turns)
    require(len(rows) == 64 and all(len(r[g]) == 27 for r in rows for g in GRIDS),
            'Incomplete replay')
    groups = {}
    for label, indices in prior.fit.GROUPS.items():
        old = archive[{'upright':'standing', 'all':'sequence'}.get(label, label)]
        groups[label] = {k: section(rows, indices, k == 'apart', old[k], base[label][k])
                         for k in ('all', 'apart')}
    require(pin == sources(), 'Inputs changed')
    return dict(sources=pin, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                scope='Lower thigh setting, direct chest join. Upright, right step and 25 scheduled left turns.',
                apart=base['apart'], controlsMatched=True,
                atColumns='Arm crosses the trunk within the height span of the four rows at hit chest columns.',
                aboveOnly='Same arm crosses trunk only above that local span. No inference about anatomy.',
                atBand='Arm crosses the trunk within the full band height envelope in the torso frame.',
                both='Same arm hit on both grids. Trunk flags count a crossing on either matching grid.',
                **groups, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
