"""Regression checks for the original and reflected pair comparisons."""
import unittest
from scripts import nine_pair as study


class Pair(unittest.TestCase):
    def test_previous_bounds(self):
        d = study.c.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        controls = study.c.read(study.mesh.previous.OUTPUT)['channels']
        self.assertEqual(len(d['channels']),4)
        for r,old in zip(d['channels'],controls,strict=True):
            self.assertEqual((r['grid'],r['waistIndex']),(old['grid'],old['waistIndex']))
            self.assertEqual(r['start']['upper'],old['upper'])
            self.assertEqual(r['controlHits'],[True,True])
            self.assertGreaterEqual(r['start']['upper'],r['all']['upper'])
            self.assertGreater(r['all']['upper'],r['edges']['upper'])
            self.assertGreater(r['edges']['upper'],150+d['gapMm'])
            self.assertTrue(r['prismControl'])
            self.assertEqual(r['hits'],[False,False])
            self.assertEqual(r['expandedHits'],[False,False])
            self.assertEqual(r['reflectedHits'],[False,True])
            self.assertLess(r['mirrored']['upper'],106)

    def test_scope(self):
        d = study.c.read(study.OUTPUT)
        self.assertEqual((d['shape'],d['reference'],d['moments']),('short',17,7910))
        self.assertFalse(d['anyHit'])
        self.assertFalse(d['anyExpandedHit'])
        self.assertAlmostEqual(d['gapMm'],3.7335357)
        self.assertAlmostEqual(d['worstReflectedBoundMm'],105.68865,places=4)
        for k in ('batteryPlaced','balance','loadedMotion','fitVerified'):
            self.assertIsNone(d[k])
