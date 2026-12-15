"""Regression checks for the revised floor transfer and its incomplete lift."""
import unittest
from scripts import nine_floor as n


class Floor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = n.b.read(n.OUTPUT)
        cls.pairs = cls.data['pairs']

    def test_sources(self):
        self.assertEqual(self.data['sources'],n.sources())
        self.assertEqual(len(self.pairs),7)
        self.assertEqual(len({r['rawHash'] for p in self.pairs for r in p['runs']}),14)
        self.assertEqual(self.data['gearKg'],30)
        for k in ('fullRange','armMotion','verifiedAdjustment'):
            self.assertIsNone(self.data[k])

    def test_failure_retained(self):
        failure, = [p for p in self.pairs if not p['complete']]
        self.assertEqual((failure['kg'],failure['name']),(120,'near'))
        early, = [p for p in self.pairs if p['name']=='earlier']
        self.assertEqual(early['branch'],failure['branch'])
        for a,b in zip(failure['runs'],early['runs'],strict=True):
            self.assertIsNone(a['trip'])
            block = a['ascent']
            self.assertEqual(block['stop'],'ground returned')
            self.assertAlmostEqual(block['endS'],1.219,delta=.001)
            self.assertLess(block['stats']['maxGapMm'],.18)
            self.assertEqual([x for x in block['approach'] if x[0]<=1000],
                             [x for x in b['ascent']['approach'] if x[0]<=1000])
            self.assertTrue(b['trip']['load']['endFraction']<.34)

    def test_recovery(self):
        for pair in self.pairs:
            self.assertEqual([r['dt'] for r in pair['runs']],[.0005,.00025])
            self.assertTrue(pair['sameStop'])
            if not pair['complete']:
                continue
            for r in pair['runs']:
                trip = r['trip']
                load = trip['load']
                self.assertEqual(trip['endS'],24)
                self.assertIsNone(trip['stop'])
                self.assertEqual(load['pause']['count'],round(1/r['dt'])+1)
                self.assertAlmostEqual(load['endN']/load['startN'],load['endFraction'])
                self.assertAlmostEqual(load['endN']/load['weightN'],load['endShare'])
                self.assertGreater(load['endWallN'],0)
                self.assertEqual(load['curve'][-1],[24000,round(load['endN'],3)])
                self.assertEqual(n.gaps(trip['events'],load['firstS'],r['dt'],24)['lateMs'],
                                 load['loss']['lateMs'])
                if pair['name']=='old':
                    self.assertGreater(load['endFraction'],.99)
                    self.assertLess(load['maxErrorN'],2)
                else:
                    self.assertTrue(.28<load['endFraction']<.34)
                    self.assertGreater(load['maxErrorN'],600)
                    self.assertGreater(load['loss']['lateMs'],30)
                    self.assertGreater(load['estimateChangeMm'],.65)
                    self.assertLess(load['maxLateGapMm'],.02)
                    self.assertTrue(all(2<x<5 for x in load['edgeShiftMm']))
