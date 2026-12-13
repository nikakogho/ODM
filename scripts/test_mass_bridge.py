import json
import unittest
from math import fsum

from scripts.mass_bridge import ROOT, read_sources, reconcile


class MassBridgeTests(unittest.TestCase):
    def setUp(self):
        self.data = read_sources()

    def test_snapshot_and_totals(self):
        r = reconcile(self.data)
        saved = json.loads((ROOT / "project/mass-bridge.json").read_text(encoding="utf-8"))
        self.assertEqual(r, saved)
        self.assertEqual(sum(b["rows"] for b in r["basis"]), 107)
        self.assertEqual(r["groupCount"], 31)
        self.assertAlmostEqual(fsum(b["kg"] for b in r["basis"]), r["totalKg"])
        self.assertAlmostEqual(r["priorKg"] + r["addedKg"], r["totalKg"])
        self.assertEqual(r["retainedInsidePriorKg"], 1.5)
        self.assertAlmostEqual(r["totalKg"], 66.74300191040862)

    def test_conflicts(self):
        r = reconcile(self.data)
        self.assertAlmostEqual(r["catalogueKg"], 43.777225712)
        self.assertAlmostEqual(r["gapTo40Kg"], 26.74300191)
        trials = r["scenarios"]
        self.assertEqual([x["equipmentKg"] for x in trials if x["belowCatalogue"]],
                         [5, 10, 20, 30, 40])
        self.assertEqual([x["equipmentKg"] for x in trials if x["gapKg"] > 0],
                         [5, 10, 20, 30, 40, 50, 60])
        self.assertEqual(trials[-1]["gapKg"], 0)

    def test_duplicate_entry(self):
        rows = self.data["inventory"]["components"]
        rows.append(rows[0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            reconcile(self.data)

    def test_relocation_drift(self):
        self.data["relocated"]["components"][0]["mass_kg"] += 0.1
        with self.assertRaisesRegex(ValueError, "Relocation"):
            reconcile(self.data)

    def test_incorrect_carry_over(self):
        self.data["before"]["components"][0]["mass_kg"] += 0.1
        with self.assertRaisesRegex(ValueError, "Prior mass"):
            reconcile(self.data)

    def test_gas_double_count(self):
        rows = self.data["inventory"]["air_inventory"]["gas_rows"]
        rows.append(rows[0])
        with self.assertRaisesRegex(ValueError, "Gas rows"):
            reconcile(self.data)
