"""Public regression checks for the equal-travel electrical comparison."""
from itertools import product
import unittest

import numpy as np

from scripts import single_motor as model


class Channel(unittest.TestCase):
    def test_two_thermal_halves(self):
        power = np.array([3.,18.,6.,0.])
        full = model.heat(26.,power,.1,10.,2.,25.)
        np.testing.assert_allclose(full,model.heat(26.,power/2,.1,5.,4.,25.))
        self.assertAlmostEqual(full[0],26.025)

    def test_signed_current_and_rolling_peak(self):
        np.testing.assert_allclose(model.follow([10.,-10.,0.],.001,.002),[5.,-2.5,-1.25])
        peak,start = model.rms_window(np.array([1.,-3.,4.,1.]),.5)
        self.assertAlmostEqual(peak,(25/2)**.5)
        self.assertEqual(start,.5)


class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = model.READ(model.OUTPUT)
        cls.rows = {(r['kg'],r['sign'],r['dt']):r for r in cls.data['rows']}

    def test_inputs(self):
        self.assertEqual(self.data['sources'],model.sources())
        self.assertEqual(self.data['plan'],model.cases.PLAN)
        self.assertEqual(len(self.data['rows']),12)
        self.assertEqual(set(self.rows),set(product((60,120),(-1,0,1),(.0005,.00025))))
        for old in model.READ(model.prior.OUTPUT)['rows']:
            row = self.rows[old['kg'],old['sign'],old['dt']]
            self.assertEqual(row['originalHash'],old['result']['framesHash'])
            self.assertEqual(row['shared']['appliedImpulseNms'],old['result']['appliedImpulseNms'])

    def test_completion_and_resolution(self):
        self.assertEqual(len(self.data['pairs']),6)
        for p in self.data['pairs']:
            self.assertTrue(p['passed'] and p['comparison']['both_missions_passed'])
            a,b = [self.rows[p['kg'],p['sign'],dt] for dt in model.cases.PLAN['steps']]
            self.assertLess(abs(a['deltaPercent']-b['deltaPercent']),.01)
            for r in (a,b):
                self.assertTrue(r['passed'] and r['shared']['passed'])
                self.assertFalse(r['points']['missingAny'])
                self.assertLess(r['coupled']['maxTemperatureGapK'],1e-9)
                self.assertLess(r['coupled']['totalAbsNetWorkJ'],1e-9)
                self.assertEqual(2*r['audit']['steps'],r['coupled']['calls'])

    def test_demand(self):
        for (kg,sign,dt),r in self.rows.items():
            a,b,z = r['before'],r['after'],r['audit']
            self.assertEqual(z['clipped'],0)
            self.assertEqual(z['limitExceededSteps'],0)
            self.assertLess(z['peakEffectiveNm'],z['singleLimitNm'])
            self.assertLess(z['maxSpeedError'],1e-8)
            self.assertLess(z['reverseWorkJ'],0)
            self.assertGreater(z['minimumDCW'],0)
            self.assertGreater(b['batteryJ'],z['busEnergyJ'])
            self.assertAlmostEqual(z['busEnergyJ'],b['workJ']+b['copperJ']+z['escLossJ'],places=6)
            self.assertLess(abs(a['driveJ']-b['driveJ']),.01)
            self.assertGreater(b['copperJ'],1.8*a['copperJ'])
            self.assertAlmostEqual(r['deltaPercent'],100*(b['batteryJ']/a['batteryJ']-1))
            self.assertLess(abs(r['deltaPercent']-(24 if kg==60 else 43.5)),.2)
            for n,v in [(2,a),(1,b)]:
                self.assertGreater(v['reverseS'],0)
                self.assertGreater(v['peakA'],v['peakSecondA'])
                self.assertGreater(v['peakSecondA'],v['rmsA'])
                self.assertLess(v['peakA'],100)
                self.assertAlmostEqual(v['copperJ'],n*v['rmsA']**2*.1485608171*v['endS'],places=6)
