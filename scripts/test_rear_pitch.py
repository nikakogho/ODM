"""Independent control, support equation and envelope checks."""
from copy import copy
from math import cos, sin
import unittest
from unittest.mock import patch

import numpy as np

from scripts import rear_pitch as rear


class RearPitch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = tuple(sorted(rear.hashes().items()))
        cls.ref, cls.profile, cls.params, cls.cells = rear._inputs(cls.key)

    def test_matched_control_and_old_floor(self):
        self.assertEqual(self.ref['kg'], 60)
        self.assertTrue(self.ref['reproduced'])
        self.assertEqual((self.ref['upperKg'], self.ref['lowerKg']), (51, 49))
        self.assertEqual(self.params[2], .020)
        self.assertIn('scripts/rear_pitch.py', dict(self.key))
        with patch.object(rear.cargo.model, 'configuration', rear.cargo.configuration):
            actual = rear.pb.control(self.ref)['result']
        self.assertGreaterEqual(actual['share'], .1)
        left, _, floor = self.cells
        i = np.searchsorted(left, actual['lower'], side='right')-1
        f = self.params[0]
        self.assertGreaterEqual(rear.pitch.bounds.spring(f, actual['upper']-actual['lower']), floor[i])
        prior = {r['origin']: r['minDepthMm'] for r in rear.cargo.limits()
                 if r['kg'] == 60 and r['profile'] == 'short'}
        self.assertEqual(prior, dict(waist=-71.379022, hip=-85.652102))
        for row in rear.limits():
            k = row['origin']
            self.assertGreater(row['minDepthMm'], prior[k]+2.8)
            # The centred mass reproduces the old control under either origin.
            centre = [f.original[j]*1000+self.profile['waist'][j]-self.profile[k][j] for j in (1, 2)]
            floors = {r['origin']: r['minDepthMm'] for r in rear.limits(centre[0], centre[0])}
            self.assertLessEqual(floors[k], centre[1])

    def test_direct_support_over_disc_and_contact_offsets(self):
        f, mid, radius, _, fraction, neutral, lo, hi = self.params
        left, _, floor = self.cells
        count = 0
        for angle in np.linspace(lo, hi, 21):
            i = np.searchsorted(left, angle, side='right')-1
            for direction in np.linspace(-np.pi, np.pi, 11):
                for tilt in (-.02, -.01, 0, .01, .02):
                    trial = copy(f)
                    trial.neutral = neutral+tilt
                    trial.mid = rear.V.add(mid, (0, radius*cos(direction), radius*sin(direction)))
                    h = f.end[2]-f.law.wall_plane_z_m+rear.pb.z(rear.V.sub(trial.mid, f.eye), angle)
                    low, high = rear.force_limits(f, h, h)
                    _, loads = rear.pb.support(trial, angle)
                    normal = sum(loads)
                    self.assertTrue(low <= normal <= high)
                    if abs(loads[0]-loads[1]) > fraction*normal:
                        continue
                    count += 1
                    arm = rear.pb.y(rear.V.sub(f.eye, trial.mid), angle)
                    external = normal*arm+(loads[0]-loads[1])*f.span*cos(angle-trial.neutral)/2
                    external += f.weight*rear.pb.z(rear.V.sub(rear.V.scale(f.joint, f.upper), f.eye), angle)
                    self.assertGreaterEqual(-external, floor[i])
        self.assertGreater(count, 200)

    def test_height_and_refinement(self):
        def floors(*args):
            return np.array([r['minDepthMm'] for r in rear.limits(*args)])
        np.testing.assert_array_equal(floors(), [-67.489438, -82.750484])
        np.testing.assert_array_equal(floors(420, 420), floors())
        self.assertTrue(np.all(floors(-150, -150) > floors(0, 250)))
        self.assertTrue(np.all(floors(0, 250) > floors()+9))
        coarse = rear.torque_floor(self.params, 2048, 64)
        for row in rear.limits():
            old = rear.necessary(self.ref, self.profile, row['origin'], self.params, coarse, -150, 420)
            self.assertTrue(0 <= row['minDepthMm']-old['minDepthMm'] < .1)
        for args in [(-151, 400), (200, 100), (0, 421), (0, float('nan'))]:
            with self.assertRaises(ValueError):
                rear.limits(*args)


if __name__ == '__main__':
    unittest.main()
