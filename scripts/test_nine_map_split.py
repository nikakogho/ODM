"""Exhaustive small-grid comparisons for two interior-disjoint rectangular boxes."""
from functools import lru_cache
from itertools import combinations, product
from math import prod
from random import Random
import unittest

from scripts import nine_map_split as study


def cell_mask(dims,lo,hi,inset=0):
    nx,ny,_ = dims
    axes = [range(a+inset,b-inset) for a,b in zip(lo,hi,strict=True)]
    return sum(1 << (x+nx*(y+ny*z)) for x,y,z in product(*axes))


@lru_cache(maxsize=12)
def candidates(dims):
    boxes = []
    for bounds in product(*(combinations(range(n+1),2) for n in dims)):
        lo,hi = zip(*bounds)
        mask = cell_mask(dims,lo,hi)
        boxes.append((mask.bit_count(),mask,cell_mask(dims,lo,hi,1)))
    return sorted(boxes, reverse=True)


def brute(dims,blocked,fractional):
    """Check whole outer masks for disjointness, even if their cores are empty."""
    occupied = sum(1 << i for i in blocked)
    allowed = [(size,outer) for size,outer,core in candidates(tuple(dims))
               if not occupied & (core if fractional else outer)]
    best = allowed[0][0] if allowed else 0
    for i,(size,first) in enumerate(allowed):
        if 2*size <= best:
            break
        for j in range(i+1,len(allowed)):
            other,second = allowed[j]
            if size+other <= best:
                break
            if not first & second:
                best = size+other
                break
    return best


class Split(unittest.TestCase):
    def check_witness(self,dims,blocked,step,result):
        volume = step**3/1e6
        occupied = sum(1 << i for i in blocked)
        covered = 0
        self.assertLessEqual(len(result['boxes']),2)
        for box in result['boxes']:
            lo,hi = box['lo'],box['hi']
            for a,b,n in zip(lo,hi,dims,strict=True):
                self.assertTrue(0 <= a < b <= n)
            mask = cell_mask(dims,lo,hi)
            self.assertFalse(mask & (covered | occupied))
            self.assertEqual(mask.bit_count(), box['cells'])
            self.assertAlmostEqual(box['litres'], box['cells']*volume, places=10)
            covered |= mask
        self.assertEqual(covered.bit_count(),result['wholeCells'])
        self.assertAlmostEqual(result['wholeL'],result['wholeCells']*volume, places=10)
        self.assertAlmostEqual(result['maxLitres'],result['maxCells']*volume, places=10)
        self.assertLessEqual(result['wholeCells'],result['maxCells'])
        self.assertLessEqual(result['maxCells'],prod(dims))

    def check_grid(self,dims,blocked):
        step = 12.5
        result = study.solve(dims,blocked,step)
        self.check_witness(dims,blocked,step,result)
        self.assertEqual(result['wholeCells'],brute(dims,blocked,False))
        self.assertEqual(result['maxCells'],brute(dims,blocked,True))
        return result

    def test_all_tiny_masks(self):
        for mask in range(256):
            with self.subTest(mask=mask):
                self.check_grid([2,2,2],[i for i in range(8) if mask & (1<<i)])

    def test_touching_pair_beats_largest_first(self):
        # Two offset 4x2 regions. Choosing the 3x4 overlap first would strand a strip.
        result = self.check_grid([5,4,1],[4,9,10,15])
        self.assertEqual(result['wholeCells'],16)

    def test_partial_outer_layers_and_axis_order(self):
        rng = Random(575)
        for dims in ([1,1,1],[1,7,2],[4,3,5],[5,5,5],[5,7,6],[6,5,7],[7,6,5]):
            n = prod(dims)
            for count in sorted({0,1,n//10,n//3,n-1,n}):
                with self.subTest(dims=dims,count=count):
                    self.check_grid(dims,rng.sample(range(n),count))

    def test_archive_witnesses(self):
        report = study.read(study.OUTPUT)
        base = study.read(study.adjust.OUTPUT)
        trade = study.read(study.stock.OUTPUT)
        self.assertEqual(report['sources'], study.sources())
        for field in ('actualPacking','physicalFit','adjustmentVerified'):
            self.assertIsNone(report[field])
        for field in ('dims','stepMm','nominalL'):
            self.assertEqual(report[field], base[field])
        ten, = [r for r in trade['rows'] if r['carriedM']==10]
        self.assertEqual(report['labelsL'], ten['labelL'])
        self.assertEqual(report['tenIdealL'], ten['idealL'])
        dims = report['dims']
        self.assertCountEqual([(r['shape'],r['mask']) for r in report['rows']],
                              product(('common','short'),('guarded','openTube')))
        for row in report['rows']:
            src, = [r for r in base['rows'] if r['shape']==row['shape'] and r['mask']==row['mask']]
            mask = int(src['blockedHex'],16)
            self.assertLess(mask,1<<prod(dims))
            blocked = [i for i in range(prod(dims)) if mask & (1<<i)]
            self.check_witness(dims,blocked,report['stepMm'],row)
            self.assertEqual(row['singleL'],src['wholeL'])
            self.assertLessEqual(src['wholeCells'],row['wholeCells'])
            self.assertLessEqual(row['wholeCells'],2*src['wholeCells'])
            # Two disjoint slabs two cells thick have no mandatory interior.
            # Even a fully occupied field permits this loose upper estimate.
            self.assertGreaterEqual(min(dims),4)
            self.assertGreaterEqual(row['maxCells'],4*prod(dims)//min(dims))
            self.assertLessEqual(row['maxCells'],2*src['maxCells'])
            self.assertEqual(row['nominalExcluded'], row['maxLitres']<report['nominalL'])
            self.assertEqual(row['labelsWithinWhole'],sum(l<=row['wholeL'] for l in ten['labelL']))
