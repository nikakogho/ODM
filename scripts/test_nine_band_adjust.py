"""Check shared box dimensions and per-drawing adjustment on saved maps only."""
from hashlib import sha256
from itertools import product
from math import prod
import random
import unittest

from scripts import nine_band_adjust as study
from scripts.test_nine_lower_offset import largest_pair


def footprint(dims, size, start):
    nx, ny, _ = dims
    bits = 0
    for x, y, z in product(*(range(a, a+n) for a, n in zip(start, size, strict=True))):
        row = nx*(y+ny*z)
        bits |= (1 << (row+x)) | (1 << (row+nx-1-x))
    return bits


def brute(dims, masks):
    """Try every integer size and every legal left corner, then compare sets."""
    nx, ny, nz = dims
    half = (nx//2, ny, nz)
    best = dict(fixed=0, height=0, free=0)
    for size in product(*(range(1, n+1) for n in half)):
        starts = product(*(range(n-s+1) for n, s in zip(half, size)))
        boxes = {p: footprint(dims, size, p) for p in starts}
        places = [{p for p, bits in boxes.items() if not bits & m} for m in masks]
        if not all(places):
            continue
        cells = 2*prod(size)
        best['free'] = max(best['free'], cells)
        if set.intersection(*({(x, z) for x, _, z in ps} for ps in places)):
            best['height'] = max(best['height'], cells)
        if set.intersection(*places):
            best['fixed'] = max(best['fixed'], cells)
    return best


class BandAdjust(unittest.TestCase):
    def check_boxes(self, dims, masks, results):
        nx, ny, nz = dims
        for name, result in results.items():
            size, starts = result['size'], result['starts']
            self.assertEqual(result['cells'], 2*prod(size))
            if not result['cells']:
                self.assertEqual(starts, [])
                continue
            self.assertTrue(all(s > 0 for s in size))
            for start, blocked in zip(starts, masks, strict=True):
                for a, s, n in zip(start, size, (nx//2, ny, nz), strict=True):
                    self.assertTrue(0 <= a < a+s <= n)
                self.assertFalse(footprint(dims, size, start) & blocked)
            if name == 'fixed':
                self.assertEqual(len(set(map(tuple, starts))), 1)
            if name != 'free':
                self.assertEqual(len({(x, z) for x, _, z in starts}), 1)

    def test_tiny_grids(self):
        rng = random.Random(611)
        for dims in ((2, 1, 1), (4, 3, 2), (6, 3, 3)):
            full = (1 << prod(dims))-1
            cases = [[0], [0, full], [full ^ 1], [1, full >> 1]]
            cases.extend([rng.getrandbits(prod(dims)) for _ in range(n)]
                         for n in (1, 2, 3) for _ in range(12))
            if dims == (6, 3, 3):
                # Y-only, depth-only, and equal volumes with incompatible sizes.
                cases.extend([full ^ footprint(dims, size, start) for size, start in pair]
                             for pair in (
                                 [((3, 1, 3), (0, y, 0)) for y in (0, 2)],
                                 [((3, 3, 1), (0, 0, z)) for z in (0, 2)],
                                 [(s, (0, 0, 0)) for s in ((3, 1, 1), (1, 3, 1))]))
            for masks in cases:
                with self.subTest(dims=dims, masks=masks):
                    results = study.solve(dims, masks)
                    self.assertEqual({k: v['cells'] for k, v in results.items()}, brute(dims, masks))
                    self.check_boxes(dims, masks, results)

    def test_saved_optima(self):
        data, prior = study.read(study.OUTPUT), study.read(study.FIELD)
        self.assertEqual(data['sources'], {k: sha256((study.ROOT/k).read_bytes()).hexdigest()
                                           for k in (study.FIELD, study.BASE, study.LIMITS,
                                                     'scripts/nine_band_adjust.py')})
        self.assertEqual(data, study.report())
        dims, step = prior['dims'], prior['stepMm']
        self.assertEqual((data['dims'], data['stepMm']), (dims, step))
        self.assertEqual(data['shapes'], ['short', 'middle', 'tall'])
        masks = [int(prior['individual'][k], 16) for k in data['shapes']]
        self.assertEqual(masks[0] | masks[1] | masks[2], int(prior['blockedHex'], 16))
        results = data['results']
        self.check_boxes(dims, masks, results)
        self.assertEqual(results['fixed']['cells'], prior['pair']['cells'])
        # Even free placement cannot beat the tall drawing's independent optimum.
        # The checked height-only witnesses attain that ceiling on all drawings.
        ceiling = largest_pair(dims, masks[2])
        self.assertEqual(ceiling, 612)
        for k in ('height', 'free'):
            self.assertEqual(results[k]['cells'], ceiling)
        row, = [v for v in study.read(study.LIMITS)['rows'] if v['carriedM'] == 10]
        for k, r in results.items():
            self.assertAlmostEqual(r['litres'], r['cells']*step**3/1e6)
            self.assertEqual(r['labelsWithin'], sum(v <= r['litres'] for v in row['boundedL'][1:]))
            self.assertEqual(r['labelsWithin'], int(k != 'fixed'))

    def test_chosen_coordinates(self):
        data, prior = study.read(study.OUTPUT), study.read(study.FIELD)
        self.assertEqual(data['selected'], 'height')
        result = data['results']['height']
        step = prior['stepMm']
        for shape, start in zip(data['shapes'], result['starts'], strict=True):
            right = [prior['dims'][0]-start[0]-result['size'][0], *start[1:]]
            for box, low in zip(data['chosen'][shape], (start, right), strict=True):
                for i, a in enumerate(low):
                    centre, radius = box['centerMm'][i], box['halfMm'][i]
                    edge = prior['originMm'][i]+step*(a+prior['offsets'][i])
                    self.assertAlmostEqual(centre-radius, edge)
                    self.assertAlmostEqual(centre+radius, edge+step*result['size'][i])
        for k in ('physicalFit', 'installedVolume', 'loadedMotion'):
            self.assertIsNone(data[k])
