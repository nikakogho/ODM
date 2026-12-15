"""Upper bounds for two independently positioned lower boxes on the saved grid."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path

from scripts import nine_lower_limit as prior

ROOT, read = prior.ROOT, prior.read
FIELD, DEMAND = prior.pair.FIELD, prior.pair.DEMAND
OUTPUT = 'project/nine-free-limit.json'


def sources():
    return prior.sources() | {k: sha256((ROOT/k).read_bytes()).hexdigest()
                              for k in (prior.OUTPUT, 'scripts/nine_free_limit.py')}


def _ceiling(size, rows):
    """Enumerate all depth and height intervals, then maximal clear x runs."""
    nx, ny, nz = size
    # One axis without a complete cell can span at most two cell widths.
    best = max(min(2, n)*prod(size)//n for n in size)
    full = (1 << nx)-1

    def expanded(lo, hi, n):
        return min(n, hi+1)-max(0, lo-1)

    for z0 in range(nz):
        columns = [full]*ny
        for z1 in range(z0+1, nz+1):
            columns = [a & b for a, b in zip(columns, rows[z1-1], strict=True)]
            depth = expanded(z0, z1, nz)
            for y0 in range(ny):
                clear = full
                for y1 in range(y0+1, ny+1):
                    clear &= columns[y1-1]
                    if not clear:
                        break
                    area = depth*expanded(y0, y1, ny)
                    if area*nx <= best:
                        continue
                    runs = clear
                    while runs:
                        # Adding the lowest set bit carries across the first run.
                        first = runs & -runs
                        after = runs+first
                        x0 = first.bit_length()-1
                        x1 = (after & -after).bit_length()-1
                        best = max(best, area*expanded(x0, x1, nx))
                        runs &= after
    return best


def bound(dims, bits):
    """Upper bounds per side in cell volumes, relaxing the centre condition."""
    nx, ny, nz = dims
    if not all(type(n) is int and n > 0 for n in dims) or nx % 2:
        raise ValueError('Expected a positive grid with even width')
    if type(bits) is not int or bits < 0 or bits.bit_length() > prod(dims):
        raise ValueError('Invalid occupied cells')
    half = nx//2
    full = (1 << half)-1
    left, right, mirrored = ([[0]*ny for _ in range(nz)] for _ in range(3))
    for z in range(nz):
        for y in range(ny):
            row = ~(bits >> (nx*(y+ny*z)))
            left[z][y] = row & full
            # Reflect only x so both halves use the same coordinates.
            right[z][y] = int(format((row >> half) & full, f'0{half}b')[::-1], 2)
            mirrored[z][y] = left[z][y] & right[z][y]
    size = (half, ny, nz)
    return dict(left=_ceiling(size, left), right=_ceiling(size, right),
                mirrored=_ceiling(size, mirrored))


def report():
    pin = sources()
    control = read(prior.OUTPUT)
    data = read(FIELD)
    if control['sources'] != prior.sources():
        raise ValueError('Changed reference')
    dims, step = data['dims'], data['stepMm']
    demand, = [v for v in read(DEMAND)['rows'] if v['carriedM'] == 32]
    labels = demand['sampledL'][1:]
    rows = []
    for shape in ('short', 'middle', 'tall', 'common'):
        source, = [r for r in data['rows'] if r['shape'] == shape and r['mask'] == 'openTube']
        sides = bound(dims, int(source['blockedHex'], 16))
        equal = min(sides['left'], sides['right'])
        independent = sides['left']+sides['right']
        old, = [v for v in control['rows'] if v['shape'] == shape]
        if (equal < max(sides['mirrored'], old['sideMaxCells']) or
                independent < source['independent']['cells']):
            raise ValueError('Lost a reference bound or whole-cell witness')
        totals = dict(mirrored=2*sides['mirrored'], equalShare=2*equal, unequalShare=independent)
        litres = {k: n*step**3/1e6 for k, n in totals.items()}
        rows.append(dict(shape=shape, sideCells=sides, **{k+'L': v for k, v in litres.items()},
                         excluded32={k: sum(n > v for n in labels) for k, v in litres.items()}))
    if pin != sources():
        raise ValueError('Changed inputs')
    return dict(sources=pin, dims=dims, stepMm=step, poses=data['poses'], mask='openTube',
                sampledLabels32L=labels, sampledIdeal32L=demand['sampledL'][0], rows=rows,
                scope='One axis-aligned box in each half of the field. No mass centre constraint. '
                      'Optimistic ceilings only. The common row uses the union of the three masks.',
                attainableVolume=None, installedVolume=None, physicalFit=None, loadedMotion=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    result = report()
    with parser.parse_args().output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write('\n')
