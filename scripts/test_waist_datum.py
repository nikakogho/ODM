"""Check the landmark comparison offline, including the rotation convention."""
import unittest

import numpy as np

from scripts import waist_datum as w


class Datum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = w.g.READ(w.OUTPUT)

    def test_inputs(self):
        self.assertEqual(w.sources(),self.d['sources'])
        self.assertEqual(w.neutral(),[-104,402,658])
        self.assertEqual(self.d['neutralMm'],w.neutral())
        self.assertEqual(w.drawings(),self.d['profiles'])
        for row in self.d['profiles'].values():
            self.assertLess(row['shiftMm'][0],-74)
            self.assertGreater(row['shiftMm'][1],145)
            self.assertGreater(row['shiftMm'][2],237)
            belt,chest,shoulder = row['drawnMm']
            self.assertAlmostEqual(row['minWorstMm'],(762-(shoulder-belt))/2,places=4)
            self.assertGreater(row['minWorstMm'],157)
            self.assertLess(row['minWorstMm'],195)

    def test_rotation(self):
        a,b = np.eye(3).tolist(),[[0,1,0],[-1,0,0],[0,0,1]]
        frames = [dict(upper=m,t=i) for i,m in enumerate([a,b])]
        self.assertEqual(w.mismatch([0,0,4],frames),(0,0))
        self.assertAlmostEqual(w.mismatch([0,-3,4],frames)[0],np.sqrt(18))
        self.assertEqual(w.mismatch([0,-3,4],frames)[1],1)

    def test_runs(self):
        self.assertEqual(len(self.d['runs']),12)
        self.assertEqual(sum(r['observations'] for r in self.d['runs']),6676)
        for r,v in zip(self.d['runs'],w.g.READ(w.g.OUTPUT)['runs'],strict=True):
            for k in ['kg','sign','dt','observations']:
                self.assertEqual(r[k],v[k])
            self.assertAlmostEqual(np.linalg.norm(self.d['oldEyeFromJointMm']),np.linalg.norm(v['offset']),places=5)
            self.assertEqual(r['sharedPeakMm'],0)
            expected = {(60,False):.1443,(60,True):1.8275,(120,False):.6213,(120,True):4.4937}
            self.assertAlmostEqual(r['earlierPeakMm'],expected[r['kg'],bool(r['sign'])],places=3)
            self.assertTrue(0<r['peakS']<=v['lastS'])


if __name__=='__main__':
    unittest.main()
