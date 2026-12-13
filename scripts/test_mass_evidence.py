"""Check owned inventory against the archived model. No network access."""
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


class MassEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.data = read_json("project/mass-evidence.json")

    def test_purchase_lines(self):
        budget = read_json(self.data["inventorySource"])
        fields = ("name", "qty", "paid", "source")
        self.assertEqual(self.data["currency"], budget["currency"])
        self.assertEqual(
            [{k: r[k] for k in fields} for r in self.data["items"]],
            [{k: r[k] for k in fields} for r in budget["inventory"]],
        )
        self.assertAlmostEqual(sum(r["paid"] for r in self.data["items"]), budget["paid"])

    def test_references_do_not_become_measurements(self):
        items = self.data["items"]
        known = [r for r in items if r["referenceUnitKg"] is not None]
        self.assertEqual([r["referenceUnitKg"] for r in items], [1.4, None, None, 0.0035])
        self.assertEqual(sum(r["qty"] for r in known), self.data["referenceCount"])
        self.assertEqual(sum(r["qty"] for r in items), self.data["unitCount"])
        subtotal = sum(r["qty"] * r["referenceUnitKg"] for r in known)
        self.assertAlmostEqual(subtotal, self.data["referenceSubtotalKg"])
        self.assertTrue(all(r["measuredUnitKg"] is None for r in items))
        self.assertIsNone(self.data["measuredTotalKg"])

    def test_conditional_residuals_use_only_motors(self):
        model = read_json(self.data["modelSource"])
        pair = model["mass_by_group_kg"]["motor"]
        motors = self.data["items"][0]
        self.assertEqual(pair, self.data["modelMotorPairKg"])
        self.assertAlmostEqual(pair, motors["qty"] * motors["referenceUnitKg"])
        trials = read_json(self.data["scenarioSource"])["trials"]
        values = [t["equipment_kg"] for t in trials]
        self.assertIn(model["equipment_kg"], values)
        self.assertEqual(len(values), len(self.data["scenarios"]))
        for case, mass in zip(self.data["scenarios"], values):
            self.assertEqual(case["equipmentKg"], round(mass, 3))
            self.assertEqual(case["unexplainedKg"], round(mass - pair, 3))
