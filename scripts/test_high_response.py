"""Offline tests for the high-point comparison and incomplete missions."""
from itertools import product
import unittest

from scripts import high_response as h


class Higher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = h.READ(h.OUTPUT)
        cls.index = {(r['mode'],r['kg'],r['sign'],r['dt']):r for r in cls.d['rows']}

    def test_matching(self):
        self.assertEqual(self.d['sources'],h.sources())
        self.assertEqual(self.d['plan'],h.trial.PLAN)
        self.assertEqual(len(self.d['rows']),24)
        self.assertEqual(set(self.index),set(product(('separate','shared'),(60,120),(-1,0,1),h.STEPS)))
        for (mode,kg,sign,dt),r in self.index.items():
            start = h.trial.reference(kg)
            for key in ['inputHash','initialHash','startHash']:
                self.assertEqual(start[key],r[key])
            self.assertEqual(r['prefix'],self.index[mode,kg,0,dt]['prefix'])
            self.assertEqual(r['prefix']['count'],76)
            self.assertAlmostEqual(r['appliedImpulseNms'],sign*kg*9.80665*.025*.5)
            self.assertTrue(r['energyPass'] and r['executed'])
            self.assertEqual(r['fault'],'NONE')
            self.assertIsNone(r['tripS'])
            self.assertLess(r['peakRad'],.054)
            self.assertEqual(r['passed'],not sign or (mode=='shared' and kg==120))

    def test_residual_motion(self):
        gates = h.READ(h.SCENARIO)
        self.assertEqual(gates['development_gates']['maximum_final_com_speed_m_per_s'],.015)
        self.assertEqual(gates['development_gates']['maximum_final_body_angular_speed_rad_per_s'],.03)
        self.assertEqual(gates['runtime']['minimum_target_settle_duration']['value'],.75)
        self.assertEqual(gates['runtime']['final_hold_duration']['value'],1.)
        for (mode,kg,sign,dt),r in self.index.items():
            if not sign:
                continue
            z = r['response']
            self.assertAlmostEqual(z['throughS'],z['previousTripS'])
            self.assertLess(z['tiltRad'],.054)
            self.assertIsNotNone(z['reverseS'])
            self.assertLess(z['coast']['maxDiscrepancyNms'],.027)
            phase = r['settling']
            if not r['passed']:
                self.assertEqual(r['endS'],14)
                self.assertFalse(r['missionChecks']['completed'])
            if mode=='separate':
                self.assertEqual(phase['phase'],'TARGET_SETTLE')
                self.assertLess(phase['lateral']['maxGapS'],.75)
            else:
                self.assertEqual(phase['phase'],'BRAKE_HOLD')
                if kg==60:
                    self.assertLess(phase['yaw']['maxGapS'],1)
                    self.assertGreater(phase['yaw']['lastSecondPeak'],.03)
                    self.assertLess(phase['spin']['last'],.03)
                else:
                    self.assertEqual(r['endS'],10.57)
                    self.assertLess(phase['spin']['lastSecondPeak'],.03)

    def test_pairs(self):
        self.assertEqual(len(self.d['pairs']),12)
        for p in self.d['pairs']:
            self.assertTrue(p['full']['agreement'])
            self.assertLess(p['common']['tiltDifferenceRad'],.00002)
            self.assertEqual(p['passed'],all(self.index[p['mode'],p['kg'],p['sign'],dt]['passed']
                                            for dt in h.STEPS))
        self.assertEqual(len(self.d['plots']),4)
        for p in self.d['plots']:
            r = self.index[p['mode'],p['kg'],1,.00025]
            self.assertAlmostEqual(dict(p['values'])[2.5],r['releaseRad'])
            self.assertAlmostEqual(p['values'][-1][0],r['throughS'])
            self.assertAlmostEqual(p['values'][-1][1],r['finalRad'])
