"""Independent reconstruction of face coordinates and contact orientation."""
import json
import math
import unittest

import numpy as np

from scripts import contact_face as face


class FaceTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(face.PLAN.read_bytes())
        _, c, p, e, rise = next(face.rel.lat.poses())
        self.args = c, p, e, rise, .025

    def test_rotated_face(self):
        c, p, e, rise, d = self.args
        phi, q, y, beta = v = [.01, -.008, .02, -.09]
        centres, branches, _ = face.model(v, *self.args)
        person, carrier = branches[6]
        np.testing.assert_array_equal(person[1], carrier[1])
        np.testing.assert_array_equal(person[2], -carrier[2])
        R, P = face.rel.rotations(phi, beta)
        self.assertAlmostEqual(np.linalg.norm(person[2]), 1.)
        local = (R@P).T @ (person[1]-centres["person"]) + c["person_com_m"] + np.array([d,0,0])
        np.testing.assert_allclose(local, [-q, -y, c["back_contact_m"][2]])
        np.testing.assert_allclose((R@P).T@person[2], [0, 0, 1], atol=1e-14)
        np.testing.assert_allclose(R.T@(carrier[1]-centres["equipment"]),
                                   np.subtract(c["back_contact_m"], c["equipment_com_m"]),
                                   atol=1e-14, rtol=0)

    def test_narrow_face_excludes_solution(self):
        result = face.solve(dict(self.plan, face_x_m=[-.0001, .0001]), *self.args)
        self.assertTrue(result["valid"] and result["forces"])
        self.assertFalse(result["within"] or result["feasible"])

    def test_flat_surfaces(self):
        self.assertEqual(face.interference(self.plan, 0), 0)
        self.assertAlmostEqual(face.interference(self.plan, math.pi/6), 225.)
        self.assertAlmostEqual(face.interference(self.plan, -math.pi/6), 275.)

    def test_replay(self):
        expected = json.loads(face.PLAN.with_name("summary.json").read_bytes())
        result = face.report()
        self.assertEqual(result["hashes"], expected["hashes"])
        self.assertEqual(result["off_centre"]["feasible"], 1728)
        self.assertEqual(result["failures"], [])
        for section in ("off_centre", "flat_on_flat_replay"):
            for key, value in expected[section].items():
                self.assertAlmostEqual(result[section][key], value, places=8)
        self.assertLess(result["max_centre_error_N"], 1e-7)
        self.assertLess(result["max_mirror_error_N"], 1e-7)


if __name__ == "__main__":
    unittest.main()
