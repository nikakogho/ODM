"""Trace pelvis crossings and test a fixed inner thigh-band contour. Aggregates only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_chest_dip as prior

ROOT, read, require, pilot = prior.ROOT, prior.read, prior.require, prior.pilot
GRIDS = prior.GRIDS
JS = 'scripts/nine_thigh_edge.js'
OUTPUT = 'project/nine-thigh-edge.json'


def sources():
    pins = prior.sources()
    require(pins == read(prior.OUTPUT)['sources'], 'Changed chest comparison')
    for path in (prior.OUTPUT, JS, 'scripts/nine_thigh_edge.py'):
        pins[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return pins


def section(rows, indices, apart):
    keys = {(i, j) for i, r in enumerate(rows) for j in indices
            if not apart or all(not r[g][j]['thighs'] for g in GRIDS)}
    # Keep original drawing and pose indices for distinct-drawing counts.
    def compare(mode):
        def select(item, keep):
            if not keep:
                return dict(harness=[], equipment=[], fold=[], degenerate=[])
            if mode == 'control':
                return item
            if mode == 'extra':
                return dict(harness=item['extra'], equipment=[], fold=[], degenerate=[])
            return dict(item, harness=item['harness']+item['extra'])
        selected = [{g: [{k: select(v[k], (i, j) in keys) for k in ('before', 'after')}
                         for j, v in enumerate(r[g])] for g in GRIDS} for i, r in enumerate(rows)]
        return prior.compare(selected, indices)

    out = compare('control')
    out['n'], out['drawings'] = len(keys), len({i for i, _ in keys})
    out['extra'] = compare('extra')['harness']
    out['expanded'] = compare('expanded')['combined']
    out['trace'] = {}
    for g in GRIDS:
        hits = [hit for i,j in keys for hit in rows[i][g][j]['hits']]
        out['trace'][g] = dict(count=len(hits), lower=sum(v['lower'] for v in hits),
                               middle=sum(v['middle'] for v in hits), upper=sum(v['upper'] for v in hits),
                               minInward=min((-v['maxOuter'] for v in hits), default=None))
    return out


def verify(cur, old):
    require((cur['n'], cur['drawings']) == (old['n'], old['drawings']), 'Changed sample')
    for metric in prior.METRICS:
        for grid in (*GRIDS, 'both', 'either'):
            a, b = cur[metric][grid], old[metric][grid]
            require((a['before'], a['drawings']['before']) == (b['after'], b['drawings']['after']),
                    'Changed '+metric+' totals')
            if grid != 'both':
                require({k: v['before'] for k, v in a['byName'].items() if v['before']} ==
                        {k: v['after'] for k, v in b['byName'].items() if v['after']},
                        'Changed '+metric+' pairs')


def report():
    pin = sources()
    old = read(prior.OUTPUT)
    band = read(prior.prior.band.OUTPUT)
    lower = read(prior.prior.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k: population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    turns = [r['pose'] for r in prior.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group'] == 'left-turn']
    require(len(turns) == 25 and len(selected) == 64 and len(population) == old['eligible']
            and old['seed'] == pilot.SEED, 'Changed sample')
    with patch.object(prior, 'JS', JS):
        rows = prior.evaluate(selected, turns)
    require(len(rows) == 64 and all(len(r[g]) == 27 for r in rows for g in GRIDS),
            'Incomplete sequence')
    require(Counter(str(r['depth']) for r in rows) == read(prior.prior.fit.OUTPUT)['adjustedMmCounts'],
            'Changed standing equipment')
    result = {}
    for label, indices in prior.prior.fit.GROUPS.items():
        archive = band[{'upright':'standing', 'all':'sequence'}.get(label, label)]['apart']
        full = section(rows, indices, False)
        verify(full, old[label])
        apart = section(rows, indices, True)
        require(apart['n'] == archive['n'] and apart['drawings'] == lower[label]['apart']['drawings'],
                'Changed thigh mask')
        for g in GRIDS:
            names = {k: v['lower'] for k,v in archive[g]['byName'].items()
                     if v['lower'] and not k.startswith('Chest / ')}
            require(names == {k: v['before'] for k,v in apart['harness'][g]['byName'].items()
                              if v['before']}, 'Changed residual pairs')
        result[label] = dict(all=full, apart=apart)
    values = [v for row in rows for g in GRIDS for v in row[g]]
    losses = [v for item in values for v in item['loss']]
    require(pin == sources(), 'Changed inputs')
    return dict(sources=pin, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                offsetMm=10, chestDip=10.5, lowerDrop=0.5, controlsMatched=True,
                maxJoinError=max(v['joinError'] for v in values),
                maxShift=max(v['maxShift'] for v in values),
                bandAreaLossPercent=[round(min(losses), 6), round(max(losses), 6)],
                scope='Primary surfaces of 64 drawings. Standing, right step and 25 left turns. '
                      'Both thigh bands lower the two upper rows inward by up to 6.5 drawing units. '
                      'Hip endpoints and outer halves unchanged. No assumption of a welded thigh join.',
                trace='Counts by band crossing. Strips can overlap. minInward is the minimum inward '
                      'sine at vertices of triangles crossing the pelvis. Null if no hit.',
                apart='Both thigh meshes separate at both resolutions.',
                extra='Additional thigh self-crossing and thigh band versus panels or other primary '
                      'zones outside the earlier screen. Expanded adds these to combined.',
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
