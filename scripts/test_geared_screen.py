"""Offline checks against the public inventory, listed prices and motion identifiers."""
import unittest
from itertools import product

from scripts import geared_screen as g


class GearedScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = g.READ(g.OUTPUT)
        cls.config = cls.report['loads']
        cls.items = cls.report['integrated']

    def test_pinned(self):
        self.assertEqual(self.report['sources'],g.sources())
        result = g.compare(self.config,g.READ(g.basket.OUTPUT),g.READ(g.INPUT))
        for k,v in result.items():
            self.assertEqual(v,self.report[k])
        self.assertIsNone(self.report['compatible'])
        self.assertIsNone(self.report['bookedSavingsUsd'])

    def test_trace_scope(self):
        records = self.config['records']
        original = {(r['kg'],r['sign'],r['dt']):r for r in g.READ(g.wide.OUTPUT)['rows']}
        grid = {(r['person'],r['sign'],r['dt'],r['side']):r for r in records}
        self.assertEqual(len(records),24)
        self.assertEqual(set(grid),set(product([60,120],[-1,0,1],[.00025,.0005],['left','right'])))
        self.assertEqual(self.config['equipmentKg'],30)
        for (person,sign,dt,side),r in grid.items():
            self.assertEqual(r['framesHash'],original[person,sign,dt]['framesHash'])
            self.assertLessEqual(r['peakNm'],r['peakAllNm'])
            self.assertGreater(r['seconds'],5.45)
            self.assertLess(r['peakRpm'],46)
            self.assertLess(r['lowNm'],r['travelMeanNm'])
            self.assertLess(r['travelMeanNm'],r['peakNm'])
            if person==120:
                self.assertGreater(r['lowNm'],20)
            else:
                self.assertLess(r['peakNm'],13)
            fine = grid[person,sign,.00025,side]
            self.assertLess(abs(r['peakNm']-fine['peakNm']),.01)
            mirror = grid[person,-sign,dt,'right' if side=='left' else 'left']
            self.assertAlmostEqual(r['travelMeanNm'],mirror['travelMeanNm'],places=5)

    def test_same_items(self):
        self.assertEqual(self.report['keptKg'],18.30934)
        for item,unit,weight in zip(self.items,[6274,6215,6950],[3.16,3.2,2.8],strict=True):
            self.assertIsNone(item['installedKg'])
            self.assertIsNone(item['completeUsd'])
            self.assertAlmostEqual(item['partialKg'],2*weight+4.5+4.96+2.11+40*.082+3.45934)
            price = round(2*unit*1.082/100.004,2)
            self.assertEqual(item['pairUsd'],price)
            for n,r in enumerate(item['prices'],1):
                self.assertAlmostEqual(r['newUsd'],price+258+209.95+319.99*n)
                self.assertAlmostEqual(r['withPaidUsd'],r['newUsd']+416.29)
                self.assertAlmostEqual(r['remainingUsd'],2000-r['withPaidUsd'])

    def test_bound_and_missing_ratings(self):
        a,b,c = self.items
        self.assertGreater(a['dry120Nm'],a['ratedNm'])
        self.assertLess(b['dry120Nm'],b['ratedNm'])
        self.assertGreater(b['ideal120Nm'],b['ratedNm'])
        self.assertAlmostEqual(2*(b['ideal120Nm']/.03+40),(120+b['partialKg'])*9.80665,places=4)
        self.assertIsNone(c['ratedNm'])
        self.assertGreater(c['hypotheticalW'],375)
        old,light,heavy = self.report['separate']
        self.assertEqual(old['partialKg'],[28.98934,29.18934])
        self.assertIsNone(light['partialKg'])
        self.assertEqual(light['leftAfterCellExamplesUsd'][0],[388.05,332.05])
        self.assertGreater(heavy['partialKg'][0],35)
        self.assertTrue(all(v['brakePriceUsd'] is None for v in self.report['separate']))
