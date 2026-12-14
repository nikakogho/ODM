"""Independent checks on the virtual force comparison."""
import json
import unittest

import numpy as np

from scripts import central_pull as pull


class CentralPull(unittest.TestCase):
    def test_straight_control_and_unbalanced_parallel_forces(self):
        points = np.array([[[-100, 0, 0], [100, 0, 0]]], dtype=float)
        fixed = points + [0, 500, 0]
        for w, residual in ((.5, 0), (.6, 20)):
            v = pull.compare(points, fixed, np.array([[w, 1-w]]))
            self.assertAlmostEqual(v['directionPct'][0], 0)
            self.assertAlmostEqual(v['midpointNmPerKn'][0], residual)
            self.assertAlmostEqual(v['irreducibleNmPerKn'][0], 0)
            self.assertAlmostEqual(v['sharedMomentNmPerKn'][0], residual)

    def test_best_single_force_by_least_squares(self):
        rng = np.random.default_rng(298)
        moving = rng.uniform(-300, 300, (100, 2, 3))
        fixed = rng.uniform(-700, 700, (100, 2, 3)) + [0, 3000, 0]
        loads = rng.uniform(.1, 1, (100, 2))
        v = pull.compare(moving, fixed, loads)
        mirrored = pull.compare(moving[:, ::-1]*[-1,1,1], fixed[:, ::-1]*[-1,1,1], loads[:, ::-1]*4)
        for k in pull.KEYS:
            np.testing.assert_allclose(v[k], mirrored[k], atol=1e-9)
        for i, (p, a, w) in enumerate(zip(moving, fixed, loads)):
            u = (a-p)/np.linalg.norm(a-p, axis=1)[:, None]
            f = u*w[:, None]
            f *= 1000/np.linalg.norm(f.sum(axis=0))
            moment = np.cross(p/1000, f).sum(axis=0)
            op = np.cross(np.eye(3), f.sum(axis=0)).T
            best = np.linalg.lstsq(op, moment, rcond=1e-12)[0]
            self.assertAlmostEqual(np.linalg.norm(moment-op@best), v['irreducibleNmPerKn'][i])

    def test_undefined(self):
        z = np.zeros((1, 2, 3))
        with self.assertRaises(ValueError):
            pull.compare(z, z+1, np.zeros((1, 2)))
        with self.assertRaises(ValueError):
            pull.compare(z, z, np.ones((1, 2)))

    def test_report(self):
        v = json.loads((pull.ROOT/pull.OUTPUT).read_bytes())
        self.assertEqual(v['sources'], pull.sources())
        self.assertFalse(v['dynamicsTested'])
        self.assertEqual(v['straight']['n'], 4755)
        self.assertEqual(sum(r['duplicate'] for r in v['straight']['rows']), 1)
        self.assertEqual((v['disjoint']['n'], v['smoothed']['n']), (6,16))
        for name, r in v['turns'].items():
            self.assertEqual(r['n'], 16)
            self.assertEqual(r['parallel']['directionPct']['max'], 0)
            self.assertEqual(r['equal']['sharedMomentNmPerKn']['max'], 0)
            if name == 'translate':
                self.assertEqual(r['equal']['irreducibleNmPerKn']['max'], 0)
            else:
                for key in pull.SHARES:
                    self.assertGreater(r[key]['irreducibleNmPerKn']['min'], 0)
