"""Check the fixed two-parameter target and retain losses on individual drawings."""
import json
import unittest

import numpy as np

from scripts import panel_proportions as study


class PanelProportions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_reproduction(self):
        self.assertEqual(self.data, study.report())
        self.assertIsNone(self.data['fitVerified'])
        self.assertIsNone(self.data['materialStrain'])
        self.assertLess(self.data['maxTargetDifference'], 1e-10)

    def test_known_geometry(self):
        # Pure width and length edges force separate optima. The two diagonal
        # samples are consistent with those targets and cannot lower the bound.
        along = np.array([0., 0., 1., 1., .5, .25])
        pose = np.array([.72, .88, 1.08, 1.32, np.sqrt(1.04), np.sqrt(.84)])
        pair = study.choose(along, pose)
        np.testing.assert_allclose(pair, [.8, 1.2], rtol=0, atol=1e-9)
        mixed = study.js(json.dumps(dict(choices=[pair, [1.2, 1.2]])))
        projection = np.array(mixed['along'])
        self.assertEqual(len(projection), 560)
        np.testing.assert_allclose(mixed['targets'][0], np.sqrt(.64+.8*projection), atol=1e-11, rtol=0)
        np.testing.assert_allclose(mixed['targets'][1], 1.2, atol=1e-11, rtol=0)

    def test_no_later_pose_used(self):
        rows = self.data['drawings']
        self.assertEqual(len(rows), 13)
        old = study.read(study.single.OUTPUT)['drawings']
        for row, baseline in zip(rows, old, strict=True):
            self.assertEqual(row['id'], baseline['id'])
            self.assertEqual(len(row['runs']), 4)
            # The upright setting is independent of the motion and mass split.
            self.assertEqual(len({tuple(r['uprightChoice']['pair']) for r in row['runs']}), 1)
            for run, control in zip(row['runs'], baseline['runs'], strict=True):
                self.assertLessEqual(run['uprightChoice']['change']['upright'], study.EPS)
                for k in study.CHOICES:
                    v = run[k]
                    self.assertEqual(v['scores']['combined'], max(v['scores']['upright'], v['scores']['moving']))
                    for scene in study.single.SCENES:
                        self.assertAlmostEqual(v['scores'][scene]-control[k][scene], v['change'][scene])

    def test_counterexamples(self):
        self.assertEqual(len(self.data['cases']), 4)
        for i, case in enumerate(self.data['cases']):
            chosen = case['uprightChoice']
            self.assertEqual(chosen['bothBetter'], 11)
            self.assertEqual(chosen['eitherWorse'], 1)
            self.assertEqual(case['startChoice']['upright']['worse'], 6)
            self.assertLess(chosen['upright']['worst'], 5.06)
            self.assertLess(chosen['moving']['worst'], 18.78)
            delta = {d['id']: d['runs'][i]['uprightChoice']['change'] for d in self.data['drawings']}
            self.assertEqual([k for k,v in delta.items() if v['moving'] > study.EPS], ['chest-broad'])
            self.assertTrue(-.00011 < delta['chest-broad']['upright'] < 0.)
            self.assertGreater(delta['chest-broad']['moving'], 2.28)
            self.assertAlmostEqual(delta['middle']['moving'], 0.)
        for v in self.data['grid'].values():
            self.assertEqual(v['flips'], 0)
            self.assertLess(v['maxDifference'], .00009)
