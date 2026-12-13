"""Controls for the single matched displaced-pose clearance replay."""
import json
import math
import unittest

from scripts import relative_clearance as rc


class RelativeClearanceTests(unittest.TestCase):
    def test_carrier_moves_both_ends_of_path_and_keeps_nominal_z(self):
        _, c, p, e, rise = next(rc.rel.lat.poses())
        c["equipment_com_m"][2] = -.675
        sol = rc.rel.solve(c, p, e, rise, .025)
        lines, paths = rc.geometry(c, p, e, rise, 25, sol, -.65)
        # Reconstruct each point from the transformed eye pair alone.
        left, right = (line[0] for line in lines)
        cos, sin = [(v-u)/(2*c["eye_half_width_m"]) for u, v in zip(left[:2], right[:2])]
        self.assertAlmostEqual(cos, math.cos(sol["roll_rad"]))
        self.assertNotAlmostEqual(sin, 0)
        for i, (start, end) in enumerate(paths):
            dx = (-1 if i % 2 == 0 else 1)*c["roller_half_width_m"]
            dy = c["roller_rows_y_m"][i//2]-c["eye_y_m"]
            self.assertAlmostEqual(end[0], (left[0]+right[0])/2 + cos*dx - sin*dy)
            self.assertAlmostEqual(end[1], (left[1]+right[1])/2 + sin*dx + cos*dy)
            self.assertEqual(start[:2], end[:2])
            self.assertEqual((start[2], end[2]), (-.65, 0))
        self.assertEqual(lines[0][1][0], -c["anchor_half_width_m"])

    def test_finite_path_check_rejects_unattainable_xy_minimum(self):
        line = [[0, 0, -1], [0, 1, -1]]
        route = [[1, .5, -.65], [1, .5, 0]]
        with self.assertRaisesRegex(ValueError, "outside finite path"):
            rc.measure([line], [route], 1e-10)

    def test_threshold_equality_and_paired_changes(self):
        rows = [dict(baseline_m=b, point={"distance_m": .4}, proxy={"distance_m": v})
                for b, v in ((.015, .005), (.014, .015), (.016, .016))]
        plan = dict(hypothetical_combined_radii_mm=[5], historical_gap_mm=10)
        counts = rc.stats(rows, plan)["by_radius"][0]
        self.assertEqual(counts["proxy_overlap_or_touch"], 1)
        self.assertEqual(counts["proxy_gap_shortfall"], 1)
        self.assertEqual((counts["newly_short"], counts["no_longer_short"]), (1, 1))

    def test_frozen_replay_and_reflection(self):
        saved = json.loads((rc.ROOT / "work/relative-clearance-v1/summary.json").read_bytes())
        actual = rc.report()
        self.assertEqual(actual["hashes"], saved["hashes"])
        for key in ("max_mirror_error_m", "max_centre_error_m"):
            self.assertLessEqual(actual[key], actual["numeric_tolerance_m"])
        self.assertEqual(actual["centred"]["cases"], 432)
        self.assertEqual(actual["displaced"]["cases"], 1728)
        self.assertEqual(len(actual["viewer_scenes"]), 72)
        for a, b in zip(actual["viewer_scenes"], saved["viewer_scenes"], strict=True):
            for name in ("equipment_kg", "height_m", "rise_m", "offset_mm", "pose_index"):
                self.assertEqual(a[name], b[name])
            for name in ("point", "proxy"):
                self.assertAlmostEqual(a[name]["distance_m"], b[name]["distance_m"], delta=1e-10)
        for k in ("centred", "displaced", "by_offset", "by_mass"):
            new = actual[k] if isinstance(actual[k], list) else [actual[k]]
            old = saved[k] if isinstance(saved[k], list) else [saved[k]]
            for a, b in zip(new, old, strict=True):
                for name, value in a.items():
                    if name.endswith("_mm"):
                        self.assertAlmostEqual(value, b[name], delta=1e-7)
                    else:
                        self.assertEqual(value, b[name])
        for a, b in zip(actual["by_offset"][:2], actual["by_offset"][:1:-1], strict=True):
            self.assertEqual(a["offset_mm"], -b["offset_mm"])
            self.assertEqual(a["by_radius"], b["by_radius"])
            self.assertAlmostEqual(a["minimum_proxy_mm"], b["minimum_proxy_mm"])
        for key in ("closest", "largest_loss"):
            a, b = actual[key], saved[key]
            self.assertAlmostEqual(a["proxy"]["distance_m"], b["proxy"]["distance_m"])
            self.assertAlmostEqual(a["baseline_m"], b["baseline_m"])
