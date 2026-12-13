"""Offline checks with numeric sentinels, independent of the survey download."""

import unittest

from scripts.fit_coverage import counts, profiles, report


class CoverageTests(unittest.TestCase):
    def test_inclusive_bounds_overlap_and_unknowns(self):
        sizes = [((1, 3), (4, 6), (7, 9)), ((3, 4), (6, 7), (9, 10))]
        data = [(600, (1, 4, 7)), (700, (3, 6, 9)), (1200, (5, 4, 7))]
        result = counts(data, sizes)
        self.assertEqual(result["excluded_n"], 1)
        self.assertEqual(result["unresolved_n"], 2)
        self.assertEqual(result["proxy_joint_n"], 2)

    def test_cannot_mix_sizes(self):
        result = counts([(600, (1, 4, 5))],
                        [((1, 2), (1, 2), (5, 6)), ((3, 4), (3, 4), (5, 6))])
        self.assertEqual(result["proxy_joint_n"], 0)
        self.assertEqual(result["proxy_mixed_only_n"], 1)
        self.assertEqual(result["unresolved_n"], 1)

    def test_mass_endpoints_are_exact_tenths(self):
        result = report({"test": [(m, (1, 2, 3)) for m in (600, 601, 1199, 1200)]})
        for chart in result["charts"].values():
            self.assertEqual([v["n"] for v in chart["endpoints_kg"].values()], [1, 1])

    def test_changed_data_rejected(self):
        with self.assertRaisesRegex(ValueError, "file changed"):
            profiles(b"", 0, "0" * 64)
