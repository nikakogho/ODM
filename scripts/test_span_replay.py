"""Check the shared-spacing replay using committed data and optional local traces."""
import json
import math
import unittest

from scripts import span_replay as replay
from simulation.src.odm_sim.stage08a_multibody_3d import rotate


class ContactTests(unittest.TestCase):
    def test_closing_speed_and_compression_are_separate(self):
        law = replay.contact_law()
        # Identity pose with one separating and one approaching point at equal depth.
        state = [0., 0., law["plane_z"], 1., 0., 0., 0., 0., 0., .01, .1, 0., 0.]
        tips = [[0., -.2, .01], [0., .2, .01]]
        low, high = replay.contacts(state, tips, law)
        self.assertAlmostEqual(low[1], 150.)
        self.assertAlmostEqual(high[1], 180.)
        self.assertEqual(low[0], [0., -.2, law["plane_z"]])
        self.assertEqual(high[0], [0., .2, law["plane_z"]])
        free, capped = replay.contacts(state, [[0., .2, -.01], [0., .2, 1.]], law)
        self.assertEqual(free[1], 0.)
        self.assertEqual(capped[1], law["normal_capacity"]/2)

    def test_initial_handoff_does_not_hide_unrelated_changes(self):
        first = dict(elapsed_i2_2c_s=0, wall_normal_n=100., wall_cop_m=[0., 1., 8.],
                     wall_penetration_m=.001, left_tension_n=200.)
        second = dict(first, wall_penetration_m=.002)
        self.assertEqual(replay.paired_samples([first, second]), [second, second])
        for change in (dict(left_tension_n=201.), dict(wall_normal_n=101.),
                       dict(wall_cop_m=[0., 1.1, 8.]), dict(elapsed_i2_2c_s=.02)):
            with self.assertRaises(ValueError):
                replay.paired_samples([first, dict(second, **change)])


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = (replay.ROOT / "project/span-replay.json").read_bytes()
        cls.data = json.loads(cls.payload)
        cls.records = replay.records()

    def test_timing_and_result(self):
        self.assertEqual(self.data["source_index"], replay.SUMMARY)
        self.assertEqual(self.data["source_sha256"], replay.SUMMARY_SHA)
        self.assertEqual([r["person_kg"] for r in self.data["runs"]], list(range(60,121,10)))
        for run, record in zip(self.data["runs"], self.records, strict=True):
            summary = record["summary"]
            self.assertEqual(run["person_kg"], record["kg"])
            self.assertEqual(run["terminal_state"], summary["terminal_state"])
            self.assertEqual(run["peak_tension_n"], summary["maximum_tension_n"])
            self.assertEqual(run["final_rise_m"], summary["achieved_rise_m"])
            frames = run["frames"]
            self.assertEqual(frames[0]["t"], 0.)
            self.assertAlmostEqual(frames[-1]["t"], summary["elapsed_time_s"], delta=1e-8)
            self.assertAlmostEqual(frames[-1]["rise"], run["final_rise_m"], delta=1e-9)
            self.assertEqual(frames[-1]["phase"], "BRAKE_HOLD")
            self.assertTrue(all(0 < b["t"]-a["t"] <= .02000001 for a,b in zip(frames, frames[1:])))

    def test_wall_projection_and_pressure_centre(self):
        reference = self.records[3]["summary"]["row_audit"]["local_tips_m"]
        for run, record in zip(self.data["runs"], self.records, strict=True):
            audit = record["summary"]["row_audit"]
            tips = audit["local_tips_m"]
            self.assertAlmostEqual(math.dist(*tips), math.dist(*reference), delta=1e-12)
            for f in run["frames"]:
                for key, tip in zip(("low_contact", "high_contact"), tips):
                    rx, ry, _ = rotate(f["lower_q"], tip)
                    p = [f["lower"][0]+rx, f["lower"][1]+ry, self.data["wall_z_m"]]
                    self.assertLess(math.dist(p, f[key]), 2e-8)
                lo, hi = f["low_contact"], f["high_contact"]
                self.assertLess(lo[1], f["cop"][1])
                self.assertLess(f["cop"][1], hi[1])
                self.assertAlmostEqual(f["low_n"]+f["high_n"], f["wall_n"], delta=1.6e-6)
                fraction = (f["cop"][1]-lo[1])/(hi[1]-lo[1])
                self.assertAlmostEqual(fraction, f["high_n"]/f["wall_n"], delta=3e-8)
                self.assertGreaterEqual(min(fraction, 1-fraction), audit["minimum_share"]-3e-8)
                self.assertAlmostEqual(f["cop"][0], lo[0]+fraction*(hi[0]-lo[0]), delta=2e-8)
                self.assertEqual(f["cop"][2], self.data["wall_z_m"])

    def test_observed_changes_in_load_share(self):
        changes = {}
        for run in self.data["runs"]:
            frames = run["frames"]
            self.assertEqual(len(frames), 1+math.ceil(run["duration_s"]/.02))
            times = [b["t"] for a,b in zip(frames, frames[1:])
                     if (a["low_n"] > a["high_n"]) != (b["low_n"] > b["high_n"])]
            if times:
                changes[run["person_kg"]] = times
        self.assertEqual(changes, {70: [3.38], 80: [5.92, 7.66]})

    @unittest.skipUnless(replay.TRACES.exists(), "Local traces unavailable")
    def test_local_full_precision_export_and_corruption(self):
        self.assertEqual(replay.motion.render(replay.report()).encode(), self.payload)
        raw = json.loads((replay.TRACES / "60kg-0.5ms.json").read_bytes())
        raw["frames"][1]["body_state_26"][9] += .1
        with self.assertRaisesRegex(ValueError, "frames_hash"):
            replay.verify_trace(raw, self.records[0])
        with self.assertRaisesRegex(ValueError, "Reconstructed loads"):
            replay.verify_contacts(raw["frames"][1], raw["samples"][2],
                                   raw["summary"]["row_audit"], replay.contact_law())


if __name__ == "__main__":
    unittest.main()
