"""Offline checks with artificial sentinel values, never used for the report."""

import unittest

from scripts.fit_study import FIELDS, read_file, study


class FitStudyTests(unittest.TestCase):
    def test_measured_mass_units_endpoints_and_joint_group_membership(self):
        records = [{"weightkg": mass, **dict.fromkeys(FIELDS, i), "hipbreadth": hip}
                   for i, (mass, hip) in enumerate(zip(
                       [599, 600, 700, 700, 800, 1200, 1201],
                       [9, 2, 4, 1, 2, 3, 8]), start=1)]
        result = study(records)
        self.assertEqual(result["sample_n"], 5)
        self.assertEqual(result["endpoint_counts"], {"60": 1, "120": 1})
        self.assertEqual(result["same_mass"]["ranges_mm"]["hipbreadth"], [1, 4])
        sizes = result["two_sizes"]["waistbacklength"]
        self.assertEqual(sizes["overlap_mm"], [3, 4])
        self.assertEqual(sizes["overlap_n"], 2)
        self.assertEqual([g["n"] for g in sizes["groups"]], [3, 4])
        self.assertEqual(sizes["largest_span_mm"]["hipbreadth"], 3)

    def test_changed_file_rejected(self):
        with self.assertRaisesRegex(ValueError, "file changed"):
            read_file(b"unverified", 0, "0" * 64)
