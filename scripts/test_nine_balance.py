"""Check inversion, sensitivity to missing mass and the full registered static replay."""
import unittest

from scripts import nine_balance as study


class Balance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = study.read(study.OUTPUT)
        cls.ref = study.read(study.path.OUTPUT)['cases']

    def test_reproduce(self):
        self.assertEqual(study.report(),self.d)
        self.assertIsNone(self.d['fitVerified'])
        self.assertIsNone(self.d['loadedMotion'])

    def test_masses(self):
        inv = self.d['inventory']
        self.assertAlmostEqual(inv['boxKg']+inv['lowerKg']+inv['remainingUpperKg'],30)
        self.assertGreater(inv['excludedBeforeHarnessKg'],30)
        for key,v in inv['layouts'].items():
            self.assertGreater(v['xMm'],0)
            for row in self.d['cases']:
                r = row['layouts'][key]
                self.assertAlmostEqual(r['boxRearMm'],inv['planesMm'][row['profile']]+v['behindMm'])
                self.assertAlmostEqual(r['gapMm'],r['boxRearMm']-r['limitRearMm'])

    def test_inversion(self):
        # At the original centred solution, reversing the moment law recovers zero offset.
        for ref in self.ref:
            m = study.path.pitch.Model(**ref['model'])
            q = m.balance(1.)
            self.assertAlmostEqual(study.boundary(m,q['lower'],m.upper[0],19.3),0,places=6)
            lo,hi = study.window(m)
            for angle in (lo,m.flat,hi):
                self.assertAlmostEqual(study.share(study.reference(m,angle)),
                                       study.share(m.solve(angle,1.,study.edge(angle,m))))
            lower,upper = study.contact_window(m)
            self.assertTrue(lower<lo<m.flat<hi<upper)

    def test_balance_comparison(self):
        self.assertEqual(len(self.d['cases']),9)
        for row in self.d['cases']:
            self.assertGreater(row['controlShare'],.1)
            self.assertEqual((row['angles'],row['contactAngles']),(402,802))
            for r in row['layouts'].values():
                self.assertGreater(r['releaseRearMm'],r['limitRearMm'])
                self.assertLess(max(r['checkLinear'],r['checkAngular']),1e-6)
                self.assertEqual(r['inverseExcluded']>0,row['kg']==120)
                s = r['scenarios']
                self.assertLess(s['rear']['pitchNm'][0],s['centred']['pitchNm'][0])
                self.assertLess(s['centred']['pitchNm'][0],s['forward']['pitchNm'][0])
                for trial in s.values():
                    self.assertFalse(trial['bracketed'])
                    self.assertLess(trial['throughReleaseNm'][0],0)
                    self.assertGreater(trial['throughReleaseNm'][0],trial['pitchNm'][0])
