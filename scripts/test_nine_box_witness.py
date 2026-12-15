"""Offline box replay checks using independent columns on the recorded fine masks."""
from hashlib import sha256
from itertools import product
import unittest

from scripts import nine_box_witness as study


def maxima(mask):
    # Sweep z from back to front. Each footprint admits its smallest open depth.
    best,boxes = 0,[]
    depth = [[0]*32 for _ in range(24)]
    for z in reversed(range(16)):
        for y,row in enumerate(depth):
            for x in range(32):
                row[x] = 0 if mask>>(x+32*(y+24*z)) & 1 else row[x]+1
        for y0 in range(24):
            heights = [16]*32
            for y in range(y0,24):
                heights = list(map(min,heights,depth[y]))
                for x0 in range(32):
                    h = 16
                    for x in range(x0,32):
                        h = min(h,heights[x])
                        if h==0:
                            break
                        cells = (x-x0+1)*(y-y0+1)*h
                        if cells>best:
                            best,boxes = cells,[]
                        if cells==best:
                            boxes.append(([x0,y0,z],[x-x0+1,y-y0+1,h]))
    return best,boxes


def cells(lo,hi):
    spans = [range(a,b) for a,b in zip(lo,hi,strict=True)]
    return sum(1<<(x+32*(y+24*z)) for x,y,z in product(*spans))


class Witness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = study.read(study.OUTPUT)
        cls.field = study.read('project/nine-map-bound.json')
        cls.masks = {r['mask']:int(r['blockedHex'],16) for r in cls.field['rows']
                     if r['dims']==[32,24,16] and r['cohort']=='combined'}

    def test_sources(self):
        self.assertEqual(self.d['sources'],study.sources())
        for k in ('scripts/nine_box_witness.py','scripts/nine_box_witness.js','project/nine-map-bound.json',
                  'project/nine-sweep-map.json','project/nine-stock-trade.json','project/nine-map-transfer.json',
                  'project/nine-space-audit.json'):
            self.assertEqual(self.d['sources'][k],sha256((study.ROOT/k).read_bytes()).hexdigest())
        self.assertIsNone(self.d['physicalFit'])
        self.assertIsNone(self.d['requiredM'])
        self.assertIsNone(self.d['continuousClearance'])
        self.assertIsNone(self.d['installedVolume'])

    def test_surface_winner(self):
        mask = self.masks['surface']
        count,winners = maxima(mask)
        self.assertEqual(mask.bit_count(),9150)
        self.assertEqual(winners,[([16,1,0],[6,21,7])])
        b = self.d['box']
        self.assertEqual(b,study.choose())
        self.assertEqual(b['cells'],count)
        self.assertEqual(b['ties'],len(winners))
        self.assertEqual(b['lo'],winners[0][0])
        self.assertEqual(b['hi'],[22,22,7])
        self.assertAlmostEqual(b['litres'],count*self.field['nominalL']/12**3,12)
        occupied = cells(b['lo'],b['hi'])
        self.assertEqual(mask & occupied,0)
        self.assertEqual((self.masks['guarded'] & occupied).bit_count(),496)
        self.assertEqual(self.d['guardedInside'],496)

    def test_guard_does_not_refine_monotonically(self):
        # Bounds can contain a child cell without containing its parent.
        transfer = study.read('project/nine-map-transfer.json')
        coarse, = [r['pooled'] for r in transfer['rows'] if r['shape']=='common']
        box = coarse['box']
        inside = cells([2*x for x in box['lo']],[2*x for x in box['hi']])
        self.assertEqual(inside.bit_count(),8*box['cells'])
        self.assertEqual(self.masks['surface'] & inside,0)
        self.assertEqual((self.masks['guarded'] & inside).bit_count(),42)
        count,winners = maxima(self.masks['guarded'])
        self.assertEqual((count,winners),(228,[([14,4,0],[4,19,3])]))
        self.assertLess(count,inside.bit_count())

    def test_stock_reference(self):
        rows = study.read('project/nine-stock-trade.json')['rows']
        volume = self.d['box']['litres']
        self.assertEqual(self.d['volumeOnly'],[
            dict(carriedM=r['carriedM'],idealWithin=r['idealL']<=volume,
                 labelsWithin=sum(x<=volume for x in r['labelL'])) for r in rows])
        for length,expected in [(10,1.7557497732627858),(50,17.018907667999628)]:
            row, = [r for r in rows if r['carriedM']==length]
            self.assertAlmostEqual(max(row['labelL']),expected)
            self.assertEqual(sum(v<=volume for v in row['labelL']),3 if length==10 else 0)
            self.assertEqual(row['idealL']<=volume,length==10)

    def test_replay(self):
        first = study.read('project/nine-sweep-map.json')
        more = study.read('project/nine-pose-holdout.json')
        rows = self.d['rows']
        self.assertEqual(len(rows),6)
        for shape,n in product(('short','middle','tall'),(28,56)):
            r, = [v for v in rows if v['shape']==shape and v['mesh']==n]
            original, = [v for v in first['rows'] if v['shape']==shape]
            extra, = [v for v in more['rows'] if v['shape']==shape and v['mesh']==n]
            self.assertEqual(r['samples'],first['poses']+sum(more['groups'].values()))
            self.assertEqual(r['samples'],730)
            self.assertEqual(r['controlCount'],len(original['byMesh'][str(n)]['control'])+extra['hits'])
            for key in ('body','possible','harness','equipment'):
                self.assertEqual(r[key],[])
            if shape=='middle':
                self.assertFalse(r['walls'])
                continue
            self.assertEqual(sorted(w['kg'] for w in r['walls']),[60,120])
            for w in r['walls']:
                self.assertEqual(w['withinBody'],424 if shape=='short' else 294)
                self.assertEqual(w['boxPastWhenBodyWithin'],0)
                self.assertAlmostEqual(w['minGapWhenBodyWithinMm'],88.388 if shape=='short' else 54.689,3)
