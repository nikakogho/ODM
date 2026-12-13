"""Offline checks of chart unions, ties, sensitivity and aggregate consistency."""

from itertools import combinations
import json
from pathlib import Path
import unittest

from scripts import harness_height as study


PROJECT = Path(__file__).resolve().parents[1] / "project"


class HarnessHeightTests(unittest.TestCase):
    def test_boundaries_interior_gap_and_guard(self):
        heights = [1499, 1500, 1510, 1690, 1700, 1701, 1749, 1750, 1760, 2040, 2050, 2051]
        result = study.compare(heights, ["S", "XL"], study.CHARTS["expert"]["limits_mm"])
        self.assertEqual([result[k] for k in ("below_n", "gap_n", "above_n")], [1, 2, 1])
        self.assertEqual(result["excluded_n"], 4)
        self.assertEqual(result["guard_excluded_n"], 8)

    def test_overlap_and_ties(self):
        # Use one artificial family with duplicate heights and tied subsets.
        levels = {"a": (100, 200), "b": (150, 250), "c": (240, 300)}
        result = study.rank([160, 160, 180, 290], levels)
        self.assertEqual(result["best"]["1"]["subsets"], [["a"], ["b"]])
        self.assertEqual(result["best"]["2"]["subsets"], [["a", "c"], ["b", "c"]])
        self.assertEqual(result["best"]["2"]["unresolved_n"], 4)
        self.assertEqual(result["subsets"][3]["excluded_n"], 1)

    def test_all_heights_against_explicit_sets(self):
        heights = list(range(1400, 2101))
        for chart in study.report(heights)["charts"].values():
            for row in chart["subsets"]:
                for guard, field in ((0, "excluded_n"), (10, "guard_excluded_n")):
                    allowed = set()
                    for size in row["sizes"]:
                        lo, hi = chart["limits_mm"][size]
                        allowed.update(range(lo + guard, hi - guard + 1))
                    self.assertEqual(row[field], len(set(heights) - allowed))

    def test_saved_report_and_earlier_chart(self):
        study_data = json.loads((PROJECT / "harness-height.json").read_bytes())
        previous = json.loads((PROJECT / "coverage.json").read_bytes())
        for field in ("sample_n", "stature_mm", "mass_kg"):
            self.assertEqual(study_data[field], previous[field])
        n = study_data["sample_n"]
        self.assertEqual(n, 5428)
        for name, chart in study_data["charts"].items():
            self.assertEqual(chart["source"], study.CHARTS[name]["source"])
            expected = {k: list(v) for k, v in study.CHARTS[name]["limits_mm"].items()}
            self.assertEqual(chart["limits_mm"], expected)
            for k in (1, 2, 3):
                rows = [r for r in chart["subsets"] if r["k"] == k]
                self.assertEqual([tuple(r["sizes"]) for r in rows], list(combinations(expected, k)))
                best = chart["best"][str(k)]
                minimum = min(r["excluded_n"] for r in rows)
                self.assertEqual(best["excluded_n"], minimum)
                self.assertEqual(best["unresolved_n"], n - minimum)
                self.assertEqual(best["subsets"], [r["sizes"] for r in rows if r["excluded_n"] == minimum])
                for row in rows:
                    outside = row["excluded_n"]
                    self.assertEqual(row["unresolved_n"] + outside, n)
                    self.assertEqual(outside, row["below_n"] + row["above_n"] + row["gap_n"])
                    self.assertLessEqual(outside, row["guard_excluded_n"])
                    if name == "avao" and k != 2:
                        prior = previous["charts"][name]
                        old = prior["any_size"] if k == 3 else prior["sizes"][row["sizes"][0]]
                        self.assertEqual(outside, old["excluded_n"])
        self.assertEqual(study_data["charts"]["expert"]["best"]["3"]["excluded_n"], 11)
