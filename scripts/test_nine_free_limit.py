"""Compare the free-placement limit with independent mandatory-interior enumeration."""
from itertools import combinations, product
from math import prod
from random import Random
import unittest

from scripts import nine_free_limit as study


def brute(dims,bits):
    # For each possible pair of outside grid lines retain only the cells
    # strictly inside. Either boundary layer can be partly occupied.
    nx,ny,nz = dims
    choices = [list(combinations(range(n+1),2)) for n in (nx//2,ny,nz)]
    best = dict(left=0,right=0,mirrored=0)
    for spans in product(*choices):
        volume = prod(hi-lo for lo,hi in spans)
        valid = [True,True]
        for x,y,z in product(*(range(lo+1,hi-1) for lo,hi in spans)):
            for side,i in enumerate((x,nx-1-x)):
                if (bits>>(i+nx*(y+ny*z)))&1:
                    valid[side] = False
            if not any(valid):
                break
        for key,clear in zip(best,(*valid,all(valid)),strict=True):
            if clear:
                best[key] = max(best[key],volume)
    return best


class FreeLimit(unittest.TestCase):
    def test_brute(self):
        rng = Random(619)
        for dims in ((2,1,3),(4,5,4),(6,3,4),(8,5,3),(10,4,5),(12,6,5)):
            for fraction in (0,.02,.06,.13,.25,.45,.8,1):
                bits = sum(1<<i for i in range(prod(dims)) if rng.random()<fraction)
                with self.subTest(dims=dims,fraction=fraction):
                    self.assertEqual(study.bound(dims,bits),brute(dims,bits))

    def test_lateral_reflection_only(self):
        # The right core can match depth and height, or be in the opposite corner.
        dims = (12,6,6)
        for flip in (False,True):
            bits = (1<<prod(dims))-1
            for x,y,z in product(range(1,5),range(1,4),range(1,5)):
                bits ^= 1<<(x+12*(y+6*z))
                bits ^= 1<<(11-x+12*((5-y if flip else y)+6*z))
            expected = dict(left=180,right=180,mirrored=144 if flip else 180)
            self.assertEqual(brute(dims,bits),expected)
            self.assertEqual(study.bound(dims,bits),expected)

    def test_separate_half_boundaries(self):
        dims = (12,5,4)
        bits = sum(1<<(x+12*(y+5*z)) for x,y,z in product(range(6),range(5),range(4)))
        self.assertEqual(study.bound(dims,bits),dict(left=60,right=120,mirrored=60))

    def test_released_masks_and_demand(self):
        d = study.read('project/nine-free-limit.json')
        grid = study.read('project/nine-lower-map.json')
        demand, = [r for r in study.read('project/nine-stock-scope.json')['rows'] if r['carriedM']==32]
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['dims'],grid['dims'])
        self.assertEqual(d['poses'],734)
        self.assertEqual(d['mask'],'openTube')
        self.assertEqual(d['sampledLabels32L'],demand['sampledL'][1:])
        self.assertEqual(d['sampledIdeal32L'],demand['sampledL'][0])
        masks = {r['shape']:int(r['blockedHex'],16) for r in grid['rows'] if r['mask']=='openTube'}
        self.assertEqual(masks['common'],masks['short']|masks['middle']|masks['tall'])
        self.assertEqual(sorted(r['shape'] for r in d['rows']),sorted(masks))
        for r in d['rows']:
            side = study.bound(grid['dims'],masks[r['shape']])
            self.assertEqual(side,r['sideCells'])
            totals = dict(mirrored=2*side['mirrored'],equalShare=2*min(side['left'],side['right']),
                          unequalShare=side['left']+side['right'])
            self.assertEqual(list(totals.values()),sorted(totals.values()))
            for key,cells in totals.items():
                litres = cells*(grid['stepMm']/100)**3
                self.assertAlmostEqual(litres,r[key+'L'],places=11)
                self.assertEqual(r['excluded32'][key],sum(v>litres for v in demand['sampledL'][1:]))
        for key in ('attainableVolume','installedVolume','physicalFit','loadedMotion'):
            self.assertIsNone(d[key])
