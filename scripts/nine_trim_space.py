"""Exact small Euclidean insets of the two archived one-side storage shapes."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from math import ceil, fsum, isclose, isfinite, pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = 'project/nine-region.json'
TRIM = 'project/nine-region-trim.json'
MASS = 'project/nine-region-mass.json'
COMPARE = 'project/nine-trim-mass.json'
LINE = 'project/nine-volume.json'
OUTPUT = 'project/nine-trim-space.json'


def read(key):
    return json.loads((ROOT/key).read_bytes())


def sources():
    return {k: sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (OLD, TRIM, MASS, COMPARE, LINE, 'scripts/nine_trim_space.py')}


def coefficients(cells):
    """Coefficients of t^k (h-t)^(3-k) for half-edge h and offset t <= h."""
    space = set(map(tuple, cells))
    if not space or len(space) != len(cells) or any(
            len(c) != 3 or any(type(x) is not int for x in c) for c in space):
        raise ValueError('Expected distinct grid cells')
    counts = Counter()
    for p in space:
        for signs in product((-1, 1), repeat=3):
            # Bits 1,2,4 select axes. Only the seven cells across this
            # corner can come closer than h to a point in this octant.
            missing = {mask for mask in range(1, 8)
                       if tuple(v+s*bool(mask & (1 << i))
                                for i, (v, s) in enumerate(zip(p, signs))) not in space}
            for near in range(8):
                if any(axis in missing and axis & near for axis in (1, 2, 4)):
                    continue
                edges = sum(edge in missing and edge & near == edge for edge in (3, 5, 6))
                corner = near == 7 and 7 in missing and not edges
                counts[near.bit_count(), edges, corner] += 1
    # Missing edge neighbours exclude orthogonal quarter cylinders.
    # Intersections of two and three in the unit octant have volumes
    # 2/3 and 2-sqrt(2). A missing corner alone excludes an octant ball.
    fractions = (1, 1-pi/4, 1-pi/2+2/3, 1+sqrt(2)-3*pi/4)
    return [fsum(n*(1-pi/6 if corner else fractions[edges])
                 for (k, edges, corner), n in counts.items() if k == degree)
            for degree in range(4)]


def volume(coeff, step, inset):
    """Volume in cubic millimetres for input lengths in mm."""
    h = step/2
    if not (isfinite(h) and h > 0 and 0 <= inset <= h and len(coeff) == 4):
        raise ValueError('Offset must lie between zero and half the edge')
    return fsum(c*inset**k*(h-inset)**(3-k) for k, c in enumerate(coeff))


def crossing(coeff, step, target):
    """Bracket the last volume-only pass, without extending beyond the formula."""
    lo, hi = 0., step/2
    if not volume(coeff, step, lo) >= target > volume(coeff, step, hi):
        return None
    while hi-lo > 1e-7:
        mid = (lo+hi)/2
        if volume(coeff, step, mid) >= target:
            lo = mid
        else:
            hi = mid
    return [lo, hi]


def report():
    pins = sources()
    old, shape, mass, comparison, line = map(read, (OLD, TRIM, MASS, COMPARE, LINE))
    step = shape['stepMm']
    demand, = [r for r in mass['matches'] if r['addedKg'] == .93]
    label = demand['perSideL']
    radius = line['diameterMm']/2
    if not (old['stepMm'] == step and 2*radius == 11 < step and
            set(map(tuple, shape['cells'])) < set(map(tuple, old['cells'])) and
            shape['demandCells'] == ceil(label*1e6/step**3) == 338 and
            comparison['region']['cellsPerSide'] == len(shape['cells']) == 725 and
            comparison['sources'][TRIM] == pins[TRIM] and
            comparison['sources'][MASS] == pins[MASS]):
        raise ValueError('Changed shapes, mass or demand')
    rows = []
    for name, region in [('original', old), ('trimmed', shape)]:
        co = coefficients(region['cells'])
        samples = []
        for t in (0, 2, 4, radius, 6, step/2):
            litres = volume(co, step, t)/1e6
            samples.append(dict(insetMm=t, litres=litres, roomMl=(litres-label)*1000))
        if not isclose(samples[0]['litres'], region['perSideL'], abs_tol=1e-12):
            raise ValueError('Lost raw volume')
        rows.append(dict(shape=name, cells=len(region['cells']), coefficients=co, samples=samples,
                         crossingMm=crossing(co, step, label*1e6)))
    if pins != sources():
        raise ValueError('Changed inputs')
    return dict(sources=pins, stepMm=step, basis=demand['basis'], perSideL=label, radiusMm=radius,
                rows=rows, actualPacking=None, installedVolume=None, requiredInsetMm=None,
                minimumBendRadiusMm=None, loadedMotion=None, physicalFit=None,
                scope='Per-side Euclidean distance from the exterior, including the midplane. '
                      'The scaled label is a comparison only. Inset values are sensitivity cases.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as out:
        json.dump(result, out, allow_nan=False, indent=2)
        out.write('\n')
