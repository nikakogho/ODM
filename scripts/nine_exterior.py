"""Conditional connectivity from guard-open seeds across the full recorded field."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path

from scripts import nine_free_shape as prior

ROOT, read = prior.ROOT, prior.read
FIELD = 'project/nine-free-frames.json'
OUTPUT = 'project/nine-exterior.json'


def flood(dims, blocked, surface):
    """Return reachable bits. Do not cross a row, layer or field boundary."""
    if len(dims) != 3 or not all(type(n) is int and n > 0 for n in dims):
        raise ValueError('Invalid grid')
    count = prod(dims)
    if (not all(type(v) is int and v >= 0 and v.bit_length() <= count
                for v in (blocked, surface)) or surface & ~blocked):
        raise ValueError('Expected nested masks within grid')
    full = (1 << count)-1
    reached = full ^ blocked
    allowed = full ^ surface
    axes = []
    stride = 1
    for n in dims:
        # First slice of each repeated axis block, then last slice.
        first = (full // ((1 << (stride*n))-1))*((1 << stride)-1)
        last = first << (stride*(n-1))
        axes.append((stride, first, last))
        stride *= n
    while True:
        expanded = reached
        for stride, first, last in axes:
            expanded |= ((reached & ~last) << stride) | ((reached & ~first) >> stride)
        expanded &= allowed
        if expanded == reached:
            return reached
        reached = expanded


def sources():
    return {k: sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (FIELD, 'scripts/nine_free_shape.py', 'scripts/nine_exterior.py')}


def report():
    pin = sources()
    data = read(FIELD)
    dims, step = data['dims'], data['stepMm']
    blocked, surface = (int(data[k], 16) for k in ('blockedHex', 'surfaceHex'))
    reached = flood(dims, blocked, surface)
    n = prod(dims)
    seeds = n-blocked.bit_count()
    rows = prior.analyze(dims, ((1 << n)-1) ^ reached, step)
    if data['rows'] != {k: prior.analyze(dims, v, step) for k, v in
                        [('guarded', blocked), ('surface', surface)]}:
        raise ValueError('Lost original connectivity controls')
    comparisons = []
    for v in data['comparisons']:
        if v['carriedM'] != 32:
            continue
        need = v['cellsPerSide']
        comparisons.append(dict(carriedM=32, basis=v['basis'], perSideL=v['perSideL'],
                                cellsPerSide=need, mirroredRoomCells=rows['mirrored']['largest']-need,
                                separateRoomCells=min(rows[k]['largest'] for k in ('left', 'right'))-need))
    if not comparisons or pin != sources():
        raise ValueError('Missing or changed input')
    return dict(sources=pin, dims=dims, stepMm=step, gridPoses=data['gridPoses'],
                seeds=seeds, reached=reached.bit_count(), recovered=reached.bit_count()-seeds,
                unreached=n-surface.bit_count()-reached.bit_count(), reachableHex=format(reached, 'x'),
                rows=rows, comparisons=comparisons, physicalFit=None, actualPacking=None,
                loadedMotion=None, exteriorConfirmed=None,
                scope='Full-field six-neighbour reachability through surface-open cells from guarded '
                      'open seeds. Conditional topology diagnostic only. No verified clearance.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(result, fp, indent=2, allow_nan=False)
        fp.write('\n')
