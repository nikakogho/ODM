"""Regression, analytic small-offset and independent energy checks."""
import json
import math
import unittest

import numpy as np
from scipy.optimize import root

from scripts import contact_relative as rel


class SlidingContact(unittest.TestCase):
    def setUp(self):
        _, self.c, self.p, self.e, self.rise = next(t for t in rel.lat.poses()
                                                     if t[0] == 27 and t[3] == 40)

    def test_force_based_linearisation(self):
        # At the nominal centred pose each strap pair has T/L = pg per metre.
        # Hence the relative lateral displacement is -0.5 m times the roll.
        p, e, c = self.p, self.e, self.c
        s, A, H = c["eye_half_width_m"], c["anchor_half_width_m"], c["anchor_y_m"]
        C = (p+e)*(H*s*s/(A-s)**2+s*A/H)+.1*e
        slope = -p/(C-.5*p)
        d = 1e-5
        r = rel.solve(c, p, e, 0., d)
        self.assertTrue(r["feasible"])
        self.assertAlmostEqual(r["roll_rad"]/d, slope, places=8)
        self.assertAlmostEqual(r["slide_x_mm"]/1000/d, -.5*slope, places=8)
        eye, _ = rel.mid(c, 0., r["roll_rad"])
        self.assertAlmostEqual(eye[0]/d, -H*s*slope/(A-s), places=8)

    def test_reconstructed_energy_stationary(self):
        args = self.c, self.p, self.e, self.rise, .025
        r = rel.solve(*args)
        phi, q = r["roll_rad"], r["slide_x_mm"]/1000

        def energy(angle, lateral):
            # Impose lengths directly from endpoints, without calling stationarity.
            def model(ab):
                return rel.pose([angle, lateral, *ab], *args)
            fit = root(lambda ab: model(ab)[2][2::2], [0., 0.])
            centres, branches, errors, value = model(fit.x)
            self.assertLess(max(map(abs, errors)), 1e-11)
            rear = branches[6]
            np.testing.assert_allclose(rear[0][1], rear[1][1])
            np.testing.assert_allclose(rear[0][2], -rear[1][2])
            return value

        h = 1e-6
        for a, b in [(h, 0.), (0., h)]:
            gradient = (energy(phi+a, q+b)-energy(phi-a, q-b))/(2*h)
            self.assertLess(abs(gradient), 1e-5)

    def test_mirror_and_fixed_lengths(self):
        for d in [.01, .025]:
            a, b = (rel.solve(self.c, self.p, self.e, self.rise, k*d) for k in (-1, 1))
            self.assertLess(max(a["length_error_m"], b["length_error_m"]), 1e-9)
            self.assertAlmostEqual(a["slide_x_mm"], -b["slide_x_mm"])
            self.assertAlmostEqual(a["pitch_rad"], b["pitch_rad"])
            self.assertAlmostEqual(a["energy_J"], b["energy_J"])
            np.testing.assert_allclose(a["loads"], b["loads"][rel.lat.MIRROR], atol=1e-8, rtol=0)

    def test_replay(self):
        expected = json.loads(rel.PLAN.with_name("summary.json").read_bytes())
        actual = rel.report()
        self.assertEqual(expected["hashes"], actual["hashes"])
        self.assertFalse(actual["failures"])
        self.assertEqual(actual["off_centre"]["feasible"], 1728)
        for key in ("by_mass", "by_offset"):
            for left, right in zip(expected[key], actual[key], strict=True):
                for field in left:
                    self.assertAlmostEqual(left[field], right[field], places=8)


if __name__ == "__main__":
    unittest.main()
