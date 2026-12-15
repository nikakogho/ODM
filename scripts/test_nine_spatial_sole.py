"""Check hinge registration, lateral symmetry and both independent drawing meshes."""
from hashlib import sha256
from math import cos, pi, sin
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from scripts import nine_descent_replay as descent, nine_spatial_sole as sole


class SpatialSole(unittest.TestCase):
    def test_registration_at_hold(self):
        cases = sole.read('project/nine-flex-hold.json')['rows']
        self.assertEqual(len(cases), 4)
        for row in cases:
            y, _, origin, reduced, _ = descent.setup(row)
            rings = sole.geometry(row['shape'], row['kg'])
            expected = descent.clearance(y, origin, reduced)
            self.assertGreater(expected, .4)
            np.testing.assert_allclose(sole.clearance(y, origin, rings), expected, atol=1e-12, rtol=0)

    def test_random_orientations_against_both_meshes(self):
        rng = np.random.default_rng(677)
        for shape, kg in [('short', 60), ('tall', 120)]:
            rings = sole.geometry(shape, kg)
            angle = sole.model(shape, kg)['flat']
            reference = Rotation.from_rotvec([-angle, 0, 0]).as_matrix()
            for name, n in [('viewer', 32), ('dense', 64)]:
                points = np.array(sole.meshes()[shape][name])/1000
                local = points @ reference.T
                # The largest original radius is 44 drawing units.
                profile, = [v for v in sole.read('project/rig-profiles.json')['profiles']
                            if v['id'] == shape]
                bound = 44*profile['stature']/640000*(1-cos(pi/n))
                for _ in range(80):
                    q = rng.normal(size=4)
                    rot = Rotation.from_quat(q[[1, 2, 3, 0]]).as_matrix()
                    origin = rng.normal(size=3)
                    state = np.r_[rng.normal(size=3), q, rng.normal(size=13)]
                    actual = np.array(sole.clearance(state, origin, rings))
                    discrete = (local @ rot[1]).min(axis=1)+origin[1]+state[1]
                    self.assertTrue(np.all(discrete-actual >= -1e-12))
                    self.assertTrue(np.all(discrete-actual <= bound+1e-12))
                    state[3:7] *= -3.
                    np.testing.assert_allclose(sole.clearance(state, origin, rings), actual, atol=1e-12)

    def test_roll_side_and_zero_state(self):
        for shape, kg in [('short', 60), ('tall', 120)]:
            base = sole.model(shape, kg)
            rings = sole.geometry(shape, kg)
            mesh = np.array(sole.meshes()[shape]['dense'])
            spacing = (mesh[1, 0, 0]-mesh[0, 0, 0])/1000
            gaps = []
            for roll in (-pi/180, pi/180):
                r = Rotation.from_euler('xz', [base['flat'], roll])
                state = np.r_[0., -base['sole'][0][0], 0., r.as_quat()[[3, 0, 1, 2]]]
                left, right = sole.clearance(state, np.zeros(3), rings)
                self.assertAlmostEqual(right-left, spacing*sin(roll), places=12)
                self.assertLess(min(left, right), 0.)
                self.assertGreater(max(left, right), 0.)
                gaps.append((left, right))
            np.testing.assert_allclose(gaps[0], gaps[1][::-1], atol=1e-12)
            with self.assertRaises(ValueError):
                sole.clearance(np.zeros(20), np.zeros(3), rings)

    def test_public_gaps(self):
        saved = sole.read(sole.OUTPUT)
        self.assertEqual(saved['sources'], sole.sources())
        for path, digest in saved['sources'].items():
            self.assertEqual(sha256((sole.ROOT/path).read_bytes()).hexdigest(), digest)
        motion = sole.read(sole.MOTION)['rows']
        for row in saved['rows']:
            self.assertEqual(len(row['samples']), 5)
            for sample in row['samples']:
                for key in ('leftMm', 'rightMm'):
                    self.assertAlmostEqual(sample[key], sample['planarMm'], places=8)
            first, = [v['trial']['summary']['landing']['first'] for v in motion
                      if (v['shape'], v['dt']) == (row['shape'], row['dt'])]
            contact, = [s for s in row['samples'] if s['stage'] == 'contact']
            self.assertEqual(first['tick'], contact['tick'])
            self.assertGreater(contact['leftMm'], 0)
            self.assertAlmostEqual(contact['leftMm'], first['gapMm'], places=8)
        self.assertIsNone(saved['contactLaw'])
        self.assertIsNone(saved['physicalFit'])
