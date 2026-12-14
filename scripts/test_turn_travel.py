"""Validate the travel calculation independently of the motion capture files."""
import json
import unittest

import numpy as np
from scipy.optimize import linprog

from scripts import turn_travel as study


class TurnTravel(unittest.TestCase):
    def test_ratio(self):
        rng = np.random.default_rng(27)
        for a in [np.array([[0., 0.], [1, 2], [3, 6]]),
                  np.array([[0., 0.], [1, -1], [3, -3]]),
                  np.array([[0., 0.], [0, 1], [0, 4]]),
                  *rng.uniform(-500, 500, size=(12, 121, 2))]:
            # Separate LP with ratio weight, free intercept and maximum deviation.
            total = a.sum(axis=1)
            one = np.ones(len(a))
            constraints = np.vstack([np.column_stack([sign*total, sign*one, -one]) for sign in (1, -1)])
            result = linprog([0, 0, 1], constraints, np.r_[a[:, 1], -a[:, 1]],
                             bounds=[(0, 1), (None, None), (0, None)])
            self.assertTrue(result.success)
            self.assertAlmostEqual(result.fun, study.free_ratio(a), places=6)
            self.assertAlmostEqual(result.fun, study.free_ratio(a[:, ::-1]), places=6)

    def test_axes_and_rotation(self):
        # Lab Z up, lab Y forward. Begin facing forward and rotate about Z.
        backs = np.array([[1., 0., 0.], [0., 1., 0.]])
        forward = np.array([[0., 1., 0.], [-1., 0., 0.]])
        shift = np.array([[0., 0., 0.], [2., 4., 3.]])
        origin = shift - forward/2
        d, r = study.motion(origin-backs, origin+backs, origin+backs+forward)
        np.testing.assert_allclose(d[1], [2, 3, 4])
        np.testing.assert_allclose(r[1] @ [1., 0., 0.], [0, 0, 1])
        np.testing.assert_allclose(r[1] @ [0., 1., 0.], [0, 1, 0])
        np.testing.assert_allclose(r[1] @ [0., 0., 1.], [-1, 0, 0])

    def test_symmetry_and_wall(self):
        points = np.array([[-3., 0., 0.], [3., 0., 0.]])
        start = points, points + [0, 1000, 0], np.zeros(3), 10.
        left = np.array([[-3., 0., 0.], [-3., 10., 1.]])
        right = left + [6, 0, 0]
        window = left, right, right + [0, 6, 0]
        result = study.trial(window, start)
        self.assertAlmostEqual(result['peak'], 0)
        # Lab Y advances 10 mm toward the wall while lab Z rises 1 mm.
        self.assertAlmostEqual(result['common'], 1000-np.hypot(999, 10))
        self.assertTrue(result['wall'])
        self.assertFalse(study.trial(window, start, mode='rotate')['wall'])

    def test_archive(self):
        report = json.loads((study.ROOT/study.OUTPUT).read_bytes())
        self.assertEqual(report['sources'], study.sources())
        self.assertFalse(report['sharedDriveTested'])
        self.assertEqual(report['records'], study.replay.rig.source.PLAN['files'])
        self.assertEqual([g['n'] for g in report['matchedGroups']], [2, 4, 1, 9])
        audit = report['audit']
        self.assertEqual((audit['distinctFrames'], audit['stretches'], audit['disjoint']['n']), (846, 6, 6))
        self.assertEqual(audit['smoothed']['wall'], 0)
        for k, r in report['matched'].items():
            self.assertEqual((r['n'], r['wall']), (16, 0))
            self.assertEqual(report['cases'][k]['n'], 37)
            for metric in ('min', 'median', 'max'):
                self.assertLessEqual(r['freeRatioMm'][metric], r['bestBiasMm'][metric])
                self.assertLessEqual(r['bestBiasMm'][metric], r['errorMm'][metric])
