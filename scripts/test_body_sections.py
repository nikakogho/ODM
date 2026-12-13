"""Offline geometry controls and aggregate profile checks."""

import json
import math
import unittest

from scripts import body_sections as sections


class GeometryTests(unittest.TestCase):
    def test_direct_polygon_and_circle(self):
        n = sections.VERTICES
        for ratio in sections.RATIOS:
            low, factor, high = sections.perimeter_factors(ratio)
            angles = [2 * math.pi * i / n for i in range(n)]
            outline = [(math.cos(t) / 2, ratio * math.sin(t) / 2) for t in angles]
            direct = math.fsum(math.dist(outline[i-1], point) for i, point in enumerate(outline))
            self.assertAlmostEqual(low, direct, places=12)
            self.assertLess(low, factor)
            self.assertGreater(high, factor)
            # Swapping the axes preserves perimeter and changes the unit width.
            reciprocal = sections.perimeter_factors(1 / ratio)[1]
            self.assertAlmostEqual(factor, ratio * reciprocal, places=12)
        self.assertEqual(sections.perimeter_factors(1)[1], math.pi)

    def test_width_signs_and_refuse_uncertain_classification(self):
        rows = [dict(thigh=math.pi, hipWidth=h) for h in (1, 3, 4)]
        result = sections.compare(rows, 1)
        self.assertEqual((result["excess_n"], result["within_n"]), (1, 2))
        self.assertEqual(result["median_excess_mm"], -1)
        self.assertEqual(result["worst_excess_mm"], 1)
        with self.assertRaisesRegex(ValueError, "Polygon bounds"):
            sections.compare([dict(thigh=math.pi, hipWidth=2)], 1)
        for bad in (0, -1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                sections.perimeter_factors(bad)

    def test_fixed_perimeter_changes_classification(self):
        row = dict(thigh=math.pi, hipWidth=1.9)
        self.assertEqual([sections.compare([row], r)["excess_n"] for r in sections.RATIOS],
                         [1, 1, 0, 0])


class ProfileTests(unittest.TestCase):
    def test_group_medians_are_computed_inside_each_subgroup(self):
        rows = [dict(stature=10, waist=w, thigh=t, torso=b, hipWidth=10*w+t)
                for w in (1, 2, 3) for t in (1, 2, 3) for b in (1, 2, 3) for _ in range(30)]
        prior = sections.body_sizes.profiles(rows)
        result = sections.profiles(rows, prior)
        self.assertEqual([p["hipWidth"] for p in result], [22, 12, 12, 21, 32, 32, 23])
        prior[0]["n"] += 1
        with self.assertRaisesRegex(ValueError, "Changed body-size"):
            sections.profiles(rows, prior)

    def test_preserve_existing_aggregates_and_compare_all_rows(self):
        def load(name):
            return json.loads((sections.ROOT / "project" / (name + ".json")).read_bytes())
        data, prior = load("body-sections"), load("body-sizes")
        for field in ("survey_revision", "sample_n", "mass_kg"):
            self.assertEqual(data[field], prior[field])
        lo, hi = load("fit")["one_size"]["ranges_mm"]["hipbreadth"]
        for p in data["profiles"]:
            self.assertTrue(lo <= p.pop("hipWidth") <= hi)
        self.assertEqual(data["profiles"], prior["profiles"])
        rows = data["comparisons"]
        self.assertEqual([r["ratio"] for r in rows], list(sections.RATIOS))
        self.assertEqual([r["excess_n"] for r in rows], [5392, 5114, 4069, 2217])
        for row in rows:
            self.assertEqual(row["within_n"] + row["excess_n"], 5428)
            self.assertEqual(row["ambiguous_n"], 0)
            self.assertLessEqual(row["median_excess_mm"], row["p95_excess_mm"])
            self.assertLessEqual(row["p95_excess_mm"], row["worst_excess_mm"])
