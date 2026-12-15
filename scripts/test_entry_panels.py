"""Reproduce the entry replay and guard against treating the drawing as motion."""
import math
import unittest

from scripts import entry_panels as entry


class EntryPanels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = entry.read(entry.OUTPUT)

    def test_reproduction(self):
        self.assertEqual(self.data, entry.report())
        self.assertIsNone(self.data['fitVerified'])
        self.assertIsNone(self.data['materialStrain'])
        self.assertEqual((self.data['wearerKg'], self.data['gearKg']), (120, 30))

    def test_orientation(self):
        cases = self.data['cases']
        motion = entry.read(entry.motion.OUTPUT)
        self.assertEqual(len(cases), 4)
        for r, run in zip(cases, motion['runs'], strict=True):
            self.assertEqual((r['layout'], r['dt']), (run['layout'], run['dt']))
            self.assertEqual((r['count'], len(r['tiltDeg'])), (121, 121))
            flat = run['angles'][0][1]
            for tilt, (_, lower, upper) in zip(r['tiltDeg'], run['angles'], strict=True):
                self.assertAlmostEqual(tilt, math.degrees(upper - lower + flat), places=8)
            self.assertAlmostEqual(r['startDeg'], r['tiltDeg'][0])
            self.assertTrue(12 < r['minDeg'] < r['startDeg'] < r['maxDeg'] < 14)

    def test_windows(self):
        rows = self.data['drawings']
        self.assertEqual(len({v['id'] for v in rows}), 13)
        for i, case in enumerate(self.data['cases']):
            self.assertEqual(case['startDominates'], 13)
            for row in rows:
                result = row['runs'][i]
                for key in entry.METRICS:
                    self.assertLessEqual(result['everyOther'][key], result['moving'][key]+1e-8)
                    self.assertLessEqual(result['moving'][key], result['combined'][key]+1e-8)
                    self.assertLessEqual(result['startPair'][key], result['combined'][key]+1e-8)
                self.assertGreater(result['startPair']['local'], result['moving']['local'])
            for name in entry.WINDOWS:
                self.assertEqual(case[name], entry.lift.summary([v['runs'][i][name] for v in rows]))
            self.assertLess(case['maxExtraLocal'], .62)
            self.assertLess(case['maxSamplingChange'], 1e-8)
            self.assertTrue(.85 < case['moving']['local']['worst'] < .9)
            self.assertTrue(9 < case['combined']['local']['worst'] < 10)
            self.assertTrue(26 < case['combined']['standingChoice']['worst'] < 28)
        self.assertLess(max(self.data['gridChange'].values()), .00052)
