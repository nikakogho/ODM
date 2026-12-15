"""Offline regression of the frozen-payout comparison with the relaxed hold."""
import json
from math import isfinite
from pathlib import Path
import unittest

from scripts import nine_lateral_law as law


class FrozenPayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior = Path(__file__).resolve().parents[1] / 'project/nine-lateral-split.json'
        cls.base = json.loads(prior.read_bytes())
        cls.data = law.read(law.OUTPUT)
        cls.rows = cls.data['rows']

    def test_offline_replay(self):
        self.assertEqual(law.report(), self.data)
        self.assertIsNone(self.data['dynamicBalance'])
        self.assertEqual(len(self.rows), 4)
        self.assertCountEqual([(r['kg'], r['dt']) for r in self.rows],
                              [(kg, dt) for kg in (60, 120) for dt in (.00025, .0005)])

    def test_same_pose_and_required_difference(self):
        eye = self.base['eyeHalfM']
        for ref, row in zip(self.base['rows'], self.rows, strict=True):
            self.assertEqual((row['kg'], row['dt']), (ref['kg'], ref['dt']))
            self.assertEqual(ref['hold']['s'], 12.)
            for src, c in zip(ref['cases'], row['cases'], strict=True):
                self.assertEqual(c['momentKgMm'], src['momentKgMm'])
                required = c['requiredVerticalDifferenceN']
                self.assertAlmostEqual(required, src['requiredVerticalDifferenceN'])
                self.assertAlmostEqual(eye*required, 9.80665*c['momentKgMm']/1000)
                left, right = c['shiftedVerticalN']
                self.assertTrue(all(isfinite(v) and v > 0 for v in (left, right)))
                self.assertAlmostEqual(c['actualVerticalDifferenceN'], right-left, places=10)
                if c['momentKgMm']:
                    self.assertLess((right-left)*src['necessaryShiftMm'], 0)
                    self.assertLess((right-left)*required, 0)
                    self.assertFalse(c['signCompatible'])
                else:
                    self.assertAlmostEqual(left, right)
                    self.assertTrue(c['signCompatible'])

    def test_reflection_exchanges_lines(self):
        for row in self.rows:
            neg, zero, pos = sorted(row['cases'], key=lambda c: c['momentKgMm'])
            for c, expected in zip((neg, zero, pos), (-65.8, 0., 65.8), strict=True):
                self.assertAlmostEqual(c['momentKgMm'], expected)
            for field in ('actualVerticalDifferenceN', 'requiredVerticalDifferenceN'):
                self.assertAlmostEqual(pos[field], -neg[field], places=10)
                self.assertAlmostEqual(zero[field], 0., places=10)
            for a, b in zip(pos['shiftedVerticalN'], reversed(neg['shiftedVerticalN']), strict=True):
                self.assertAlmostEqual(a, b, places=10)


if __name__ == '__main__':
    unittest.main()
