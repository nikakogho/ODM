"""Regression checks for the split balance and short-shape exclusion."""
import unittest
from scripts import nine_divide as d


class Divide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = d.p.read(d.OUTPUT)

    def test_budget_and_balance(self):
        r = self.data
        self.assertEqual(r['sources'], d.sources())
        self.assertEqual(r['controls'], 27)
        self.assertEqual(r['validations'], 636)
        self.assertLess(max(r['largest'].values()), 1e-7)
        self.assertEqual(r['upperKg']+r['lowerKg'], 30)
        self.assertGreater(r['excludedHeavy']['beforeHarnessKg'], 30)
        self.assertEqual(d.p.PAIR, 7)
        self.assertEqual(len(r['trials']), 4)
        for t in r['trials']:
            self.assertEqual(t['summary'], d.p.summary(t['rows']))
            self.assertEqual([t['summary'][k]['count'] for k in d.p.g.SCENARIOS],
                             [9, 7 if t['shiftMm'] == 0 else 9, 9])
            for row in t['rows']:
                for w in row['windows'].values():
                    self.assertAlmostEqual(w['start']['sharePct'], 10)
                    if w['end']:
                        self.assertAlmostEqual(w['end']['wallMm'], 0, places=5)
                        self.assertGreater(w['end']['upperWallMm'], 0)
                    else:
                        self.assertLess(w['start']['wallMm'], 0)

    def test_geometry(self):
        r = self.data
        self.assertTrue(r['fixedExcluded'] and r['bothExcluded'])
        self.assertIsNone(r['lowerPlacement'])
        self.assertIsNone(r['fitVerified'])
        self.assertEqual(len(r['channels']), 4)
        for row in r['channels']:
            self.assertAlmostEqual(row['fixed']['upper'], 38)
            self.assertGreater(row['upright']['upper'], 75)
            self.assertGreater(row['sideways']['upper'], 75)
            self.assertLess(row['uprightBoth']['upper'], 27)
            self.assertEqual(row['sidewaysBoth']['boxes'], 0)
