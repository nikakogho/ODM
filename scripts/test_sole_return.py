"""Regression checks for the unoccupied descent geometry."""
import unittest
import numpy as np
from scripts import sole_return as sole


class SoleTests(unittest.TestCase):
    def test_brackets(self):
        t = np.arange(6)
        y = np.array([0,-1,1,.01,0,-.1])
        self.assertEqual(sole.crossing(t,y,2),[3.,4.])
        self.assertIsNone(sole.crossing(t,y,5))
        self.assertIsNone(sole.crossing(t,np.zeros_like(y),0))
        self.assertIsNone(sole.crossing(t,np.full_like(y,-1),0))
        self.assertEqual(sole.summary(t,y,2)['firstBelowS'],1)

    def test_vertices(self):
        feet = [[[1,0,5],[3,-2,5]],[[2,-3,0],[-1,2,5]]]
        np.testing.assert_array_equal(sole.vertices(np.array([[0,1,0],[1,0,0]]),feet),
                                      [[-2,1],[-3,-1]])

    def test_reference(self):
        d = sole.READ(sole.OUTPUT)
        self.assertEqual(d['sources'],sole.sources())
        self.assertEqual(d['plan'],sole.PLAN)
        self.assertEqual(sum(r['n'] for r in d['rows']),4126)
        self.assertEqual(len(d['rows']),4)
        for kg,bracket,low,count in [(60,[17.98,18.0],18.82,53),(120,[17.32,17.34],18.04,13)]:
            steps = {r['dt']:r for r in d['rows'] if r['kg']==kg}
            self.assertEqual(set(steps),{.0005,.00025})
            for dt,r in steps.items():
                self.assertEqual(r['centre']['crossS'],bracket)
                self.assertEqual(len(r['profiles']),13)
                crossings = 0
                for name,p in r['profiles'].items():
                    self.assertGreater(p['joint']['lowestGroundMm'],64.8)
                    self.assertEqual(p['waist']['groundCrossS'] is not None,name=='tall')
                    self.assertEqual(p['waist']['startMm']<0,name=='tall' and kg==60)
                    for key in ['waist','joint']:
                        q = p[key]
                        self.assertEqual(q['crossS'],bracket)
                        self.assertEqual(q['viewerCrossS'],bracket)
                        self.assertEqual(q['lowestS'],low)
                        self.assertLess(q['meshDifferenceMm'],1e-6)
                        self.assertLess(q['leftRightGapMm'],1e-7)
                        self.assertGreater(q['beforeMm'],-3.1e-6)
                    self.assertEqual(len(p['poses']),17)
                    self.assertIsNone(p['poses']['left-step']['crossS'])
                    self.assertGreater(p['poses']['left-step']['minimumMm'],9)
                    for pose,v in p['poses'].items():
                        other = steps[.00025]['profiles'][name]['poses'][pose]
                        self.assertLess(abs(other['minimumMm']-v['minimumMm']),.028)
                        self.assertEqual(v['crossS'] is not None,v['minimumMm']<0)
                        crossings += int(pose!='stand' and v['crossS'] is not None)
                    if dt==.00025:
                        for pose,points in p['outlines'].items():
                            self.assertEqual(len(points),12)
                            self.assertAlmostEqual(min(y for x,y in points),p['poses'][pose]['minimumMm'],4)
                self.assertEqual(crossings,count)
