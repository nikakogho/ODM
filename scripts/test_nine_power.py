"""Regression tests for signed energy, crossed model fields and legacy cooling."""
from copy import deepcopy
import unittest

from scripts import nine_power as p


class PowerStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = p.b.read(p.OUTPUT)
        cls.rows = cls.data['rows']
        cls.model = cls.data['model']

    def test_six_replays(self):
        self.assertEqual(self.data['sources'],p.sources())
        self.assertEqual([(r['kg'],r['shape'],r['dt']) for r in self.rows],
                         [(*pair,h) for pair in p.cases.PAIRS for h in p.study.STEPS])
        for r in self.rows:
            job = r['kg'],r['shape'],r['dt'],1.9
            row = dict(r,model=self.model)
            self.assertEqual(p.verify(row,job),row)
            self.assertAlmostEqual(r['netJ'],3600*(r['drawWh']-r['reverseWh']),6)
            self.assertAlmostEqual(r['packJ'],r['netJ']+r['lossJ'],6)
            self.assertGreater(r['lossJ'],0)
            self.assertGreater(r['peakPhaseA'],r['maxBusA'])
            up,down = r['phases']
            self.assertEqual(up['negativeSteps'],0)
            self.assertTrue(4<down['negativeS']<5)
            self.assertGreater(down['belowMinusOneWSteps']*r['dt'],3.9)
            self.assertGreater(down['drawJ'],down['returnedJ'])
            self.assertTrue(.03<r['reverseWh']<.04)
            bad = deepcopy(row)
            bad['phases'][1]['returnedJ'] += 1
            with self.assertRaises(ValueError):
                p.verify(bad,job)

    def test_sign(self):
        rows = [(2,50,100,104),(-1,51,-51,-50),(0,50,0,0),(-.01,50,-.5,-.49)]
        d = p.cases.summarize(rows,.1)
        self.assertEqual((d['negativeSteps'],d['belowMinusOneWSteps']),(2,1))
        self.assertEqual(d['drawJ'],10)
        self.assertAlmostEqual(d['returnedJ'],5.15)
        self.assertAlmostEqual(d['negativeS'],.2)

    def test_distinct_equipment(self):
        pack,drive = [self.data['priced'][k] for k in ('pricedPack','pricedDrive')]
        self.assertEqual((self.model['ratio'],drive['ratio']),(16,9))
        self.assertEqual((self.model['capacityAh'],pack['capacityAh']),(9,5))
        self.assertEqual((self.model['parallel'],pack['parallel']),(2,1))
        self.assertEqual(self.model['series'],pack['series'])
        self.assertIsNone(pack['regenA'])
        self.assertIsNone(drive['matchedControlResponse'])
        for k in ('pricedTrajectory','pricedEnergyWh','compatible','completeCostUsd'):
            self.assertIsNone(self.data[k])

    def test_mass(self):
        a = self.data['mass']
        self.assertEqual(a,p.allowances(p.b.read('project/nine-ledger.json'),
                                       p.b.read('project/nine-weights.json'),p.b.read('project/carried-mass.json')))
        self.assertEqual(a['creditedKg'],0)
        self.assertIsNone(a['verifiedOverlapKg'])
        self.assertEqual((a['controllerAndCoolingKg'],a['otherElectricalKg']),(.8,1.2))
        base,*parts = a['rows']
        self.assertGreater(base['overallKg'][0],.58)
        for row in parts:
            self.assertLess(row['overallIfRemovedKg'][1],0)
            self.assertLess(row['upperIfRemovedKg'][1],-.45)
            self.assertAlmostEqual(row['maxPackIfRemovedKg']-row['maxPackForUpperKg'],.8)
            self.assertAlmostEqual(row['maxPackForUpperKg'],2.5+row['upperKg'][0])
