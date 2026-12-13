"""Local geometry controls and reconstruction of the six archived minima."""
from hashlib import sha256
import json
import math
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from scripts import box_clearance as study


class BoxTests(unittest.TestCase):
    def check(self, start, end, expected):
        segment = np.array([start, end], dtype=float)
        lo, hi = -np.ones(3), np.ones(3)
        for line in (segment, segment[::-1]):
            d, t, x, y = study.nearest(line, lo, hi)
            self.assertAlmostEqual(d, expected)
            self.assertTrue(0 <= t <= 1 and np.all(lo <= y) and np.all(y <= hi))
            self.assertAlmostEqual(math.dist(x, y), d)
            self.assertLess(study.numerical_error(line, lo, hi, d), 1e-8)

    def test_face_edge_corner_and_endpoint(self):
        self.check((0, 2, 0), (0, 4, 0), 1)
        self.check((1, 3, 0), (3, 1, 0), math.sqrt(2))
        self.check((1, 3, 2), (3, 1, 2), math.sqrt(3))
        self.check((2, 0, 0), (3, 0, 0), 1)  # Infinite extension would hit.

    def test_crossing_tangent_and_degenerate(self):
        self.check((-3, 0, 0), (2, 0, 0), 0)
        self.check((-2, 0, 0), (0, 2, 0), 0)
        self.check((0, 0, 0), (0, 0, 0), 0)
        self.check((2, 2, 2), (2, 2, 2), math.sqrt(3))

    def test_rotated_separating_plane(self):
        Q = Rotation.from_rotvec([.22, -.3, .8]).as_matrix()
        origin = np.array([-.3, 1., 2.])
        segment = np.array([[1, 3, 0], [3, 1, 0]]) @ Q.T + origin
        corners = np.array(list(study.product((-1., 1.), repeat=3))) @ Q.T + origin
        on_segment = segment.mean(axis=0)
        on_box = Q @ [1., 1., 0.] + origin
        self.assertAlmostEqual(study.separation(segment, corners, on_segment, on_box), math.sqrt(2))

    def test_receipt_and_analytic_centred_distances(self):
        summary = json.loads(study.PLAN.with_name("summary.json").read_bytes())
        for name, digest in summary["hashes"].items():
            self.assertEqual(sha256((study.ROOT / name).read_bytes()).hexdigest(), digest)
        for family, expected in zip(study.GROUPS, [math.hypot(205, 20), 250, 50]):
            self.assertAlmostEqual(summary["centred"][family]["min_mm"], expected)
        self.assertLess(max(summary["checks"].values()), 1e-8)

    def test_recover_minima_using_contact_as_origin_reference(self):
        summary = json.loads(study.PLAN.with_name("summary.json").read_bytes())
        fp = json.loads(study.face.PLAN.read_bytes())
        poses = {(i, e): (c, p, rise) for i, c, p, e, rise in study.face.rel.lat.poses()}
        for name, n in (("centred", 432), ("displaced", 1728)):
            group = summary[name]
            self.assertEqual(group["cases"], n)
            for family, count in zip(study.GROUPS, (2, 4, 4)):
                row = group[family]
                self.assertEqual(row["segments"], n*count)
                self.assertEqual(row["touch_or_intersect"], 0)
                w = row["witness"]
                e, d = w["equipment_kg"], w["offset_mm"]
                c, p, rise = poses[w["pose_index"], e]
                sol = study.face.solve(fp, c, p, e, rise, d/1000)
                origin, R, paths, _ = study.geometry(c, p, e, rise, d, sol, -.65)
                # Separate frame construction, using signed face coordinates.
                f = np.array([sol["face_x_mm"], sol["face_y_mm"], 0.])/1000
                v = [sol["roll_rad"], -f[0], -f[1], sol["pitch_rad"]]
                _, branches, _ = study.face.model(v, c, p, e, rise, d/1000)
                Q = Rotation.from_euler("ZX", [v[0], v[3]]).as_matrix()
                back = branches[6][0][1] - Q @ f
                np.testing.assert_allclose(Q, R, atol=1e-13)
                np.testing.assert_allclose(origin, back, atol=1e-13)
                segment = paths[family][w["segment"]]
                xyz = (1-w["t"])*segment[0] + w["t"]*segment[1]
                np.testing.assert_allclose(xyz, w["segment_xyz_m"], atol=1e-10)
                nearest = np.clip(Q.T @ (xyz-back), summary["box_min_m"], summary["box_max_m"])
                np.testing.assert_allclose(back + Q@nearest, w["box_xyz_m"], atol=1e-10)
                self.assertAlmostEqual(1000*math.dist(xyz, back + Q@nearest), row["min_mm"])
