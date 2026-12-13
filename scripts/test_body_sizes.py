"""Synthetic grouping controls and independent aggregate cross-checks."""

from collections import Counter
from itertools import permutations, product
import json
from pathlib import Path
import unittest

from scripts import body_sizes as sizes


PROJECT = Path(__file__).resolve().parents[1] / "project"


class GroupingTests(unittest.TestCase):
    def test_midpoint_minimises_largest_error(self):
        for target in product(range(5), repeat=3):
            for name, linked in sizes.LINKS.items():
                assigned = sizes.assignment(3, target, name)
                if name == "height":
                    self.assertEqual(assigned, (3, 3, 3))
                    continue
                if name == "independent":
                    self.assertEqual(assigned, target)
                    continue
                self.assertEqual(len({assigned[i] for i in linked}), 1)
                for i in set(range(3)) - set(linked):
                    self.assertEqual(assigned[i], target[i])
                best = min(max(abs(target[i] - x) for i in linked) for x in range(5))
                self.assertEqual(max(abs(a - b) for a, b in zip(assigned, target)), best)
        self.assertEqual(sizes.assignment(0, (0, 3, 4), "waistThigh"), (2, 2, 4))

    def test_distinct_heights_and_monotone_path_by_enumeration(self):
        targets = [(0, 0, 0), (0, 2, 0), (2, 1, 0), (1, 2, 2), (2, 2, 2), (2, 1, 0)]
        counts = Counter(targets)
        weights = []
        for path in set(permutations((0, 0, 1, 1, 2, 2))):
            cell = [0, 0, 0]
            matches = counts[tuple(cell)]
            for axis in path:
                cell[axis] += 1
                matches += counts[tuple(cell)]
            weights.append(matches)
        self.assertEqual(len(weights), 90)
        rows = [{"stature": h} for h in (10, 10, 11, 11, 11, 11)]
        result = sizes.controls(rows, [(0, *t) for t in targets], 3)
        self.assertEqual(result["increasing_exact_n"], max(weights))
        self.assertEqual(result["height_lookup_exact_n"], 3)
        self.assertEqual(result["distinct_triples"], 5)

    def test_spans_and_tied_quantiles(self):
        rows = [dict(waist=w, thigh=8, torso=9) for w in (1, 1, 2, 3, 8)]
        labels = [(0, w, 1, 1) for w in (0, 0, 0, 1, 1)]
        self.assertEqual(len(sizes.slice_by(rows, "waist", 0, 5)), 2)
        self.assertEqual(sizes.percentile(range(1, 21), 95), 19)
        def span(method):
            return sizes.score(rows, labels, method, True)["axes"]["waist"]["max_span_mm"]
        self.assertEqual(span("height"), 7)
        self.assertEqual(span("independent"), 5)


class AggregateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((PROJECT / "body-sizes.json").read_bytes())

    def test_match_existing_paired_waist_back_study_at_all_resolutions(self):
        previous = json.loads((PROJECT / "adjustment.json").read_bytes())
        self.assertEqual(self.data["sample_n"], previous["n"])
        by_levels = {r["levels"]: r for r in previous["comparisons"]}
        for result in (self.data, *self.data["sensitivity"]):
            old = by_levels[result["levels"]]
            new = result["strategies"]
            self.assertEqual(new["waistTorso"]["exact_n"], old["diagonal"])
            self.assertLessEqual(result["controls"]["increasing_exact_n"], old["linked"])
            self.assertEqual(new["independent"]["exact_n"], previous["n"])
            self.assertLessEqual(new["height"]["exact_n"], result["controls"]["height_lookup_exact_n"])
            self.assertLessEqual(new["common"]["exact_n"], result["controls"]["increasing_exact_n"])

    def test_aggregate_profiles_ranges_and_tails(self):
        data = self.data
        self.assertEqual(data["sample_n"], 5428)
        self.assertEqual(len(data["profiles"]), 7)
        for p in data["profiles"]:
            self.assertEqual(set(p), {"id", "label", "n", *sizes.FIELDS})
            self.assertGreaterEqual(p["n"], 30)
            for k in sizes.FIELDS:
                lo, hi = data["ranges_mm"][k]
                self.assertTrue(lo <= p[k] <= hi)
        coverage = json.loads((PROJECT / "coverage.json").read_bytes())
        self.assertEqual(data["ranges_mm"]["stature"], coverage["stature_mm"])
        self.assertEqual(len(data["tails"]), 4)
        for tail in data["tails"].values():
            self.assertGreaterEqual(tail["n"], 272)
            self.assertEqual(tail["strategies"]["independent"]["exact_n"], tail["n"])
            for name, item in tail["strategies"].items():
                self.assertLessEqual(item["worst_error"], data["strategies"][name]["worst_error"])
                self.assertLessEqual(item["exact_n"], item["within_one_n"])
                self.assertLessEqual(item["within_one_n"], tail["n"])
