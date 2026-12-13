import unittest
from math import fsum

from scripts.climb_scope import SOURCES, compare, read, report


class ClimbScopeTests(unittest.TestCase):
    def test_replay_across_both_archived_totals(self):
        result = report()
        self.assertEqual(result, read("project/climb-scope.json"))
        summary = read(SOURCES["summary"])
        self.assertAlmostEqual(result["originalKg"], summary["equipment_kg"])
        self.assertAlmostEqual(result["retainedKg"] + result["priorStageKg"]
                               + result["priorEndpointsKg"], summary["equipment_kg"])
        self.assertAlmostEqual(result["carrierKg"], fsum(r["kg"] for r in result["carrierGroups"]))
        self.assertEqual(sum(r["rows"] for r in result["carrierGroups"]), 100)

    def test_distinct_ownership(self):
        result = report()
        self.assertAlmostEqual(result["carrierKg"], 59.54300191)
        self.assertAlmostEqual(result["retainedKg"], result["carrierKg"] + 2 + 0.6)
        self.assertAlmostEqual(result["gapTo40Kg"], 22.14300191)
        for key in ("wearableKg", "fixedSiteKg", "additionalCostUsd", "totalCostUsd"):
            self.assertIsNone(result[key])

    def test_refuse_unreviewed_scope(self):
        items = read(SOURCES["inventory"])["components"]
        items[0]["owner"] = "fixed"
        with self.assertRaisesRegex(ValueError, "Inventory changed"):
            compare(items, read("project/mass-bridge.json"))

    def test_refuse_changed_total(self):
        bridge = read("project/mass-bridge.json")
        bridge["totalKg"] -= 1
        with self.assertRaisesRegex(ValueError, "Archived mass mismatch"):
            compare(read(SOURCES["inventory"])["components"], bridge)
