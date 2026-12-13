"""Synthetic controls and cross-checks on saved subgroup aggregates."""

from fractions import Fraction
import json
import unittest

from scripts import rig_profiles as study


def example(chest, hip, mass):
    return {**dict.fromkeys(study.MM, 100), "chestWidth": chest, "hipWidth": hip,
            "mass": mass, "proportion": Fraction(chest, hip)}


class SyntheticTests(unittest.TestCase):
    def test_contrast_uses_paired_ratios_before_aggregation(self):
        rows = [example(20, 50, 790)] * 30 + [example(30, 30, 800)] * 55
        rows += [example(40, 20, 810)] * 31
        rows += [example(50, 5, 811)] * 90 + [example(5, 50, 789)] * 90
        pair, n = study.contrasts(rows)
        self.assertEqual(n, 116)
        self.assertEqual([p["n"] for p in pair], [30, 31])
        self.assertEqual([p["massKg"] for p in pair], [79, 81])
        self.assertEqual([p["chestWidth"] for p in pair], [20, 40])

    def test_ambiguous_and_small_groups_stop(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            study.contrasts([example(20, 30, 800)] * 120)
        with self.assertRaisesRegex(ValueError, "Small group"):
            study.profile([example(30, 40, 800)] * 29, "test", "Test")
        with self.assertRaisesRegex(ValueError, "Empty"):
            study.contrasts([example(20, 30, 789)] * 120)

    def test_measurement_proxy_and_paired_heights(self):
        source = {field: 100 for field in study.fit_forms.FIELDS.values() if " - " not in field}
        source.update(stature=1700, thighcircumference=600, weightkg=804, buttockdepth=253,
                      acromialheight=1420, chestbreadth=260, hipbreadth=390)
        rows = [study.measure(dict(source, chestheight=c, waistheightomphalion=w))
                for c, w in ((1100, 900), (1150, 1000), (1200, 910))]
        p = study.profile(rows * 10, "sample", "Sample")
        self.assertEqual(p["chestHeight"], 200)
        self.assertEqual(p["shoulderHeight"], 510)
        self.assertEqual(p["hipDepth"], 253)
        self.assertEqual(p["massKg"], 80.4)
        self.assertEqual(rows[0]["proportion"], Fraction(2, 3))


def load(name):
    return json.loads((study.PROJECT / (name + ".json")).read_bytes())


class AggregateTests(unittest.TestCase):
    def test_preserve_all_previous_fields_and_tail_counts(self):
        data, prior, sizes = load("rig-profiles"), load("body-sections"), load("body-sizes")
        for field in ("survey_revision", "mass_kg", "sample_n"):
            self.assertEqual(data[field], prior[field])
        for p, old in zip(data["profiles"][:7], prior["profiles"], strict=True):
            self.assertEqual({k: p[k] for k in old}, old)
        self.assertEqual([p["n"] for p in data["profiles"][7:11]],
                         [sizes["tails"][k]["n"] for k in
                          ("stature_low", "stature_high", "mass_low", "mass_high")])

    def test_aggregate_schema_and_dimensions(self):
        data = load("rig-profiles")
        self.assertEqual((len(data["profiles"]), len({p["id"] for p in data["profiles"]})), (13, 13))
        limits = load("body-envelope")["landmarks_mm"]
        ranges = load("body-sizes")["ranges_mm"]
        ranges.update({k: limits[name] for k, name in study.fit_forms.FIELDS.items() if name in limits})
        ranges["hipDepth"] = limits["buttockdepth"]
        ranges["shoulderWidth"] = load("fit")["one_size"]["ranges_mm"]["biacromialbreadth"]
        for p in data["profiles"]:
            self.assertEqual(set(p), {"id", "label", "massKg", "n", *study.MM})
            self.assertGreaterEqual(p["n"], 30)
            self.assertTrue(60 <= p["massKg"] <= 120)
            self.assertTrue(0 < p["chestHeight"] < p["shoulderHeight"] < p["stature"])
            for key, (lo, hi) in ranges.items():
                self.assertTrue(lo <= p[key] <= hi)
        hips, chest = data["profiles"][-2:]
        self.assertEqual((hips["id"], chest["id"]), ("hip-broad", "chest-broad"))
        self.assertLess(hips["chestWidth"], chest["chestWidth"])
        self.assertGreater(hips["hipWidth"], chest["hipWidth"])
        self.assertLess(abs(hips["massKg"] - chest["massKg"]), 1)
