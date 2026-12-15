"""Offline checks of necessary trimming bounds for axis-aligned subboxes."""
from hashlib import sha256
import json
from math import floor, prod
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/f'nine-offset-{name}.json').read_bytes())


class Cut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard = read('guard')
        cls.space = read('space')
        tall, = [r for r in cls.guard['rows'] if r['shape']=='tall']
        cls.prior = {v['mesh']:v for v in tall['rows']}
        cls.dims = [2*h for h in cls.guard['pair'][0]['halfMm']]
        cls.original = prod(cls.dims)/1000

    def test_prior_depth_exclusion(self):
        # A point at depth d forces a cut of at least d from one face.
        self.assertAlmostEqual(self.original,950)
        self.assertEqual(self.space['representativeMm'],self.dims)
        worst = max(self.space['rows'],key=lambda r:r['coveredMl'])
        self.assertTrue(worst['basis'].startswith('CMC'))
        for view in self.prior.values():
            depth, = [d for e,d in zip(view['events'],view['shrinkMm'],strict=True)
                      if (e['clip'],e['frame'],e['side'],e['target'])==('01_02',1318,'L','L thigh band')]
            self.assertGreater(depth,5.491)
            upper = self.original*(1-depth/max(self.dims))
            self.assertLess(upper,min(worst[k] for k in ('sampledMl','lighterMl','coveredMl')))

    def test_triangle_witnesses(self):
        report = read('cut')
        self.assertEqual(report['dimsMm'],self.dims)
        self.assertAlmostEqual(report['originalMl'],self.original)
        self.assertCountEqual([r['mesh'] for r in report['rows']],[28,56])
        for row in report['rows']:
            view = self.prior[row['mesh']]
            self.assertCountEqual([e['frame'] for e in row['events']],[e['frame'] for e in view['events']])
            for event in row['events']:
                weights,vertices = event['weights'],event['verticesMm']
                self.assertIs(type(event['triangle']),int)
                self.assertGreaterEqual(event['triangle'],0)
                self.assertEqual(len(weights),3)
                self.assertAlmostEqual(sum(weights),1,places=9)
                self.assertGreaterEqual(min(weights),-1e-10)
                self.assertEqual([len(v) for v in vertices],[3]*3)
                point = [sum(w*v[i] for w,v in zip(weights,vertices,strict=True)) for i in range(3)]
                # To avoid a point one entire side of at least one coordinate
                # plane through it must be removed. Try all six face choices.
                volumes = []
                for i,(p,q,length) in enumerate(zip(point,event['pointMm'],self.dims,strict=True)):
                    self.assertAlmostEqual(p,q,places=8)
                    self.assertLess(abs(p),length/2)
                    for sign in (-1,1):
                        spans = self.dims.copy()
                        spans[i] = length/2+sign*p
                        volumes.append(prod(spans)/1000)
                # Loss is rounded down to 1e-7, so the published ceiling
                # may exceed the direct geometric result by less than 0.000095 mL.
                raw_loss = 1-max(volumes)/self.original
                self.assertEqual(event['lossFraction'],floor(raw_loss*10**7)/10**7)
                self.assertAlmostEqual(event['upperMl'],self.original*(1-event['lossFraction']))
                self.assertGreaterEqual(event['upperMl']+1e-10,max(volumes))
            best = min(row['events'],key=lambda e:e['upperMl'])
            self.assertEqual(row['frame'],best['frame'])
            self.assertEqual(row['upperMl'],best['upperMl'])
            self.assertLessEqual(row['upperMl'],self.original*(1-5.491/max(self.dims)))

    def test_inventory_comparisons(self):
        report = read('cut')
        upper = report['leftUpperMl']
        self.assertEqual(upper,max(r['upperMl'] for r in report['rows']))
        self.assertAlmostEqual(report['rightUpperMl'],self.original)
        self.assertAlmostEqual(report['totalUpperMl'],self.original+upper)
        for field in ('actualPacking','physicalFit','continuousClearance'):
            self.assertIsNone(report[field])
        for name in ('project/nine-offset-guard.json','project/nine-offset-space.json','scripts/nine_offset_cut.py'):
            self.assertEqual(report['sources'][name],sha256((ROOT/name).read_bytes()).hexdigest())
        refs = {r['basis']:r for r in self.space['rows']}
        self.assertCountEqual([r['basis'] for r in report['comparisons']],refs)
        for r in report['comparisons']:
            ref = refs[r['basis']]
            for prefix in ('sampled','lighter','covered'):
                demand = ref[prefix+'Ml']
                self.assertEqual(r[prefix+'Ml'],demand)
                self.assertAlmostEqual(r[prefix+'RoomMl'],upper-demand)
