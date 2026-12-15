"""Regression checks for the six fixed layouts and continuous height exclusion."""
import unittest
from scripts import nine_height as h

r = h.report


class Columns(unittest.TestCase):
    def test_saved_results(self):
        data = r.read(r.OUTPUT)
        self.assertEqual(data['sources'], r.sources())
        self.assertIsNone(data['newCrossings'])
        rows = [data['summary'][k] for k in h.c.KEYS]
        self.assertEqual([v['reference'] for v in rows], [0,22,22,22,0,0,0])
        self.assertEqual([v['oldHits'] for v in rows], [2807,933,929,1054,617,622,798])
        self.assertEqual([v['balanced']['rear'] for v in rows], [5,4,4,4,4,4,5])
        for v in rows:
            self.assertEqual(v['balanced']['centred'], 9)
            self.assertGreater(v['minWallMm'], 0)
            self.assertLess(v['maxError'], 1e-8)

    def test_independent_bounds(self):
        data = r.read(h.OUTPUT)
        self.assertEqual(data['sources'], h.sources())
        self.assertEqual(data['times'], 133)
        self.assertEqual({(c['grid'], c['waistIndex']) for c in data['channels']},
                         {(n,i) for n in (28,56) for i in (0,1)})
        for row in data['channels']:
            (lo, hi), = row['forbidden']
            self.assertEqual(hi, 353.4)
            self.assertAlmostEqual(row['separationUpperMm'], lo-85)
            self.assertLessEqual(lo-85, data['boundMm'])
        self.assertLess(data['boundMm'], 104)
        self.assertTrue(data['excluded'])
        self.assertIsNone(data['staggered'])
