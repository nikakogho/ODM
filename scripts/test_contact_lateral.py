"""Controls for the paired virtual statics comparison."""
import json
import math
import unittest

import numpy as np

from scripts import contact_lateral as lat


class LateralTests(unittest.TestCase):
    def setUp(self):
        _, self.c, self.p, self.e, self.rise = next(lat.poses())

    def solve(self, d, relax):
        return lat.solve(self.c, self.p, self.e, self.rise, d, relax)

    def test_checkerboard(self):
        forces = np.array([-1., 3., 5., 1.])
        result = lat.split(forces)
        self.assertGreater(result.min(), 0)
        np.testing.assert_allclose(result.sum(0), [4, 4])
        np.testing.assert_allclose(result.sum(1), [2, 6])
        np.testing.assert_allclose(result, lat.split(forces+[2,-2,-2,2]))
        self.assertLess(lat.split(np.array([-4., 1., 5., 2.])).min(), 0)

    def test_fixed_and_shifted(self):
        self.assertTrue(self.solve(0, False)["feasible"])
        self.assertFalse(self.solve(.01, False)["balanced"])
        r = self.solve(.01, True)
        self.assertTrue(r["feasible"])
        s = self.c["eye_half_width_m"]
        gap = self.c["anchor_half_width_m"] - s
        t = r["shift_mm"]/1000
        h = self.c["anchor_y_m"]-self.c["eye_y_m"]-self.rise
        z = self.c["anchor_z_m"]-self.c["eye_z_m"]
        lengths = np.array([math.hypot(gap+t, h, z), math.hypot(gap-t, h, z)])
        np.testing.assert_allclose(lengths-math.hypot(gap, h, z),
                                   np.array(r["length_changes_mm"])/1000, atol=1e-12)
        self.assertAlmostEqual(lengths[0]**2-lengths[1]**2, 4*gap*t)
        left, right = r["loads"][:2]*h/lengths
        self.assertAlmostEqual(s*(right-left), self.c["gravity_m_s2"]*self.p*.01)
        self.assertAlmostEqual(gap*(right-left), t*(right+left))

    def test_parallel_lines_control(self):
        self.c["anchor_half_width_m"] = self.c["eye_half_width_m"]
        self.assertTrue(self.solve(.01, False)["feasible"])
        self.assertEqual(self.solve(.01, True)["shift_mm"], 0.)

    def test_full_grid(self):
        actual = lat.report()
        archive = json.loads(lat.PLAN.with_name("summary.json").read_bytes())
        self.assertEqual(actual["hashes"], archive["hashes"])
        for mode, feasible in (("fixed", 0), ("relaxed", 1728)):
            rows = actual[mode]["by_offset"]
            self.assertEqual([r["cases"] for r in rows], [432]*5)
            self.assertEqual(rows[2]["feasible"], 432)
            self.assertEqual(actual[mode]["off_centre"]["feasible"], feasible)
            for a, b in zip(rows, archive[mode]["by_offset"], strict=True):
                for k in a:
                    if a[k] is None:
                        self.assertIsNone(b[k])
                    else:
                        np.testing.assert_allclose(a[k], b[k], atol=1e-8, rtol=0)


if __name__ == "__main__":
    unittest.main()
