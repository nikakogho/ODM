"""Offline replay tests using the original local archives, without integration."""
import json
import math
import unittest

from scripts import motion_replay as replay


class MotionReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = (replay.ROOT / "project/motion-replay.json").read_bytes()
        cls.data = json.loads(cls.payload)

    def test_export_reconciles_and_reproduces(self):
        self.assertEqual(replay.render(replay.report()).encode(), self.payload)
        runs = self.data["runs"]
        self.assertEqual([r["person_kg"] for r in runs], list(range(60, 121, 10)))
        self.assertEqual([len(r["frames"]) for r in runs], [543, 537, 532, 527, 523, 519, 516])

    def test_mass_weighted_positions_and_measured_contact(self):
        for run in self.data["runs"]:
            raw = replay.verified(run["source"], run["sha256"])
            masses = raw["initialization"]["derived"]
            a, b = masses["lower_mass_kg"], masses["upper_mass_kg"]
            samples = {s["elapsed_i2_2c_s"]: s for s in raw["samples"]}
            for f, source in zip(run["frames"], raw["frames"], strict=True):
                sample = samples[source["elapsed_s"]]
                centre = [(a*x+b*y)/(a+b) for x, y in zip(f["lower"], f["upper"])]
                self.assertLess(math.dist(f["com"], centre), 2e-8)
                self.assertLess(math.dist(f["cop"], sample["wall_cop_m"]), 1e-8)
                self.assertEqual(f["cop"][2], self.data["wall_z_m"])
                self.assertAlmostEqual(f["wall_n"], sample["wall_normal_n"], delta=1e-6)
                self.assertAlmostEqual(f["vy"], sample["com_velocity_m_per_s"][1], delta=1e-9)
                for field in ("lower_q", "upper_q"):
                    self.assertAlmostEqual(math.hypot(*f[field]), 1., delta=2e-10)

    def test_phase_and_sample_state_are_separate(self):
        mismatch = 0
        for run in self.data["runs"]:
            self.assertEqual(run["ascent_start_s"], 1.12)
            self.assertEqual(run["supervisor_start_s"]["ASCENT"], 1.1)
            self.assertEqual(run["frames"][-1]["phase"], "BRAKE_HOLD")
            mismatch += sum(f["phase"] != f["supervisor_state"] for f in run["frames"])
        self.assertEqual(mismatch, 13)

    def test_missing_or_changed_sample_fails_closed(self):
        run = self.data["runs"][0]
        raw = replay.verified(run["source"], run["sha256"])
        with self.assertRaises(ValueError):
            replay.join_samples(raw["frames"], raw["samples"][:-1])
        raw["samples"][1]["wall_normal_n"] += 1
        with self.assertRaises(ValueError):
            replay.join_samples(raw["frames"], raw["samples"])

    def test_changed_archive_rejected(self):
        with self.assertRaisesRegex(ValueError, "Changed archive"):
            replay.verified(replay.REPORT, "0"*64)
