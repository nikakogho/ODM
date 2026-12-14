"""Independent motion bounds and coverage regressions for the four-contact sketch."""
from itertools import combinations
import unittest

import numpy as np

from scripts import contact_fit as f


class Motion(unittest.TestCase):
    def test_pairwise(self):
        rng = np.random.default_rng(324)
        axes = rng.normal(size=(150,3))
        axes /= np.linalg.norm(axes,axis=1)[:,None]
        actual = f.demands(axes,750)
        self.assertEqual(len(actual),30)
        for i,v in enumerate(actual):
            pairs = combinations(axes[i:i+121],2)
            angle = max(np.arccos(abs(x@y)) for x,y in pairs)
            self.assertAlmostEqual(v,750*np.sin(angle/2))

    def test_bound_by_projection(self):
        rng = np.random.default_rng(45)
        normals = rng.normal(size=(28,3))
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        for layout in f.READ(f.OUTPUT)['layouts'].values():
            p = np.array(layout['tips'])
            z = np.cross(p[1]-p[0],p[2]-p[0])
            z /= np.linalg.norm(z)
            rotations = [np.linalg.qr(rng.normal(size=(3,3)))[0] for _ in range(25)]
            axes = [z@r for r in rotations]
            direct = [np.ptp((p@r)@normals.T,axis=0) for r in rotations]
            bound = f.demands(axes,750,window=2)
            for i,b in enumerate(bound):
                self.assertTrue(np.all(np.maximum(direct[i],direct[i+1])>=b-1e-8))

    def test_controls(self):
        result = f.READ(f.OUTPUT)
        self.assertEqual(result['sources'],f.sources())
        for kg,layout in result['layouts'].items():
            self.assertGreater(min(layout['depth']),0.)
            self.assertLess(layout['maxDepth'],6.60)
            np.testing.assert_allclose(np.array(layout['tips'])@layout['normal']-layout['wall'],
                                       layout['depth'],atol=1e-7,rtol=0)
            self.assertEqual(len(layout['controls']),6)
            self.assertLess(max(c['maxBoundMm'] for c in layout['controls']),.28)
            clips = result['motion'][kg].values()
            for method,n in [('raw',6243),('smoothed',6177)]:
                self.assertEqual(sum(c[method]['windows'] for c in clips),n)
                self.assertEqual(sum(c[method]['belowObserved'] for c in clips),0)
                self.assertGreater(min(c[method]['lowerBoundMm'][0] for c in clips),18.8)

    def test_pose_coverage(self):
        cases = f.READ(f.OUTPUT)['cases']
        for n in ('32','64'):
            for kg,c in cases[n].items():
                self.assertEqual(c['standing'],13)
                self.assertEqual(c['scenes'],13*7768)
                self.assertEqual(c['alignment']['withinRange'],0)
                self.assertEqual(c['alignment']['translationOnly'],1)
                self.assertEqual(c['alignment']['available']+c['alignment']['missing'],7768)
                self.assertEqual(len(c['stills']),16)
                self.assertEqual(c['stills']['left-step']['clear']+c['stills']['right-step']['clear'],0)
                t = c['tests']
                self.assertEqual(t['column']['fixed'],0)
                self.assertEqual(t['bottomLink']['fixedProfiles'],13)
                self.assertGreater(t['topLink']['fixedAllModels'],700)
                self.assertGreater(t['beltLink']['fixed'],17000)
                if n=='32':
                    self.assertEqual(c['fixedClear'],45626 if kg=='60' else 47468)
                    self.assertEqual(t['bottomLink']['fixed'],424 if kg=='60' else 402)


if __name__=='__main__':
    unittest.main()
