import json
import unittest

from scripts.site_boundary import ROOT, SOURCE, compare, report


class SiteBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.source = json.loads((ROOT / SOURCE).read_text(encoding="utf-8"))

    def test_snapshot(self):
        data = json.loads((ROOT / "project/site-boundary.json").read_text(encoding="utf-8"))
        self.assertEqual(data, report())
        self.assertEqual([r["siteKg"] for r in data["scenarios"]],
                         [0, 30.836784339, 35.336784339])
        self.assertEqual([r["marginTo40Kg"] for r in data["scenarios"]],
                         [-22.14300191, 8.693782429, 13.193782429])

    def test_every_group_counted_once(self):
        data = compare(self.source)
        masses = data["groupsKg"]
        for case in data["scenarios"]:
            self.assertCountEqual(case["carriedGroups"] + case["siteGroups"], list(masses))
            for side in ("carried", "site"):
                self.assertAlmostEqual(sum(masses[k] for k in case[side+"Groups"]),
                                       case[side+"Kg"], places=8)
            self.assertAlmostEqual(case["carriedKg"] + case["siteKg"], data["retainedKg"])
            self.assertEqual(case["combinedKg"], self.source["retainedKg"])
            self.assertAlmostEqual(case["carriedKg"] + case["marginTo40Kg"], 40)
            for key in ("extraCarriedKg", "extraSiteKg", "buildKg", "additionalCostUsd", "totalCostUsd"):
                self.assertIsNone(case[key])

    def test_reject_duplicate_group(self):
        self.source["carrierGroups"].append(self.source["carrierGroups"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compare(self.source)

    def test_reject_omitted_mass(self):
        self.source["retainedKg"] -= self.source["variableLineKg"]
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            compare(self.source)

    def test_unknown_is_not_free(self):
        self.source["harnessKg"] = None
        with self.assertRaisesRegex(ValueError, "positive"):
            compare(self.source)
