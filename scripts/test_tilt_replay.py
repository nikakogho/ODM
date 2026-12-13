"""Offline checks of the committed comparison, with no simulation run."""
import json
import math
from types import SimpleNamespace
import unittest

from scripts import tilt_replay as replay
from simulation.src.odm_sim import integration_i2_supported_transition_3d as transition


def chord(q, r):
    """Independent angle from the smaller chord between quaternion representatives."""
    u = [v/math.hypot(*q) for v in q]
    v = [w/math.hypot(*r) for w in r]
    return 4*math.asin(min(math.dist(u, v), math.dist(u, [-x for x in v]))/2)


class TiltTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = (replay.ROOT / "project/tilt-replay.json").read_bytes()
        cls.data = json.loads(cls.payload)
        cls.frames = cls.data["fixed"]["frames"]
        cls.summary = replay.verified(replay.SUMMARY, replay.SUMMARY_SHA)
        cls.control = replay.verified(replay.ACTIVE, cls.summary["source_manifest"][replay.ACTIVE])

    def test_first_fault_and_control_timing(self):
        fixed, = (r for r in self.summary["fixed"] if r["kg"] == 90)
        fault = next(x for x in fixed["transitions"] if x["state"][1] != "NONE")
        self.assertEqual(len(self.frames), 194)
        self.assertTrue(all(x["fault"] == "NONE" for x in self.frames[:-1]))
        self.assertEqual(self.frames[-1]["fault"], fault["state"][1])
        self.assertEqual(self.frames[-1]["t"], fault["sampled_s"])
        self.assertAlmostEqual(self.frames[-1]["rise"], fault["rise_m"], delta=1e-9)
        self.assertLessEqual(self.frames[-2]["tilt_rad"], self.data["limit_rad"])
        self.assertGreater(self.frames[-1]["tilt_rad"], self.data["limit_rad"])
        for i, f in enumerate(self.frames):
            self.assertAlmostEqual(f["t"], self.control["frames"][i]["elapsed_s"])
            self.assertAlmostEqual(f["cop"][1]-f["com"][1], self.data["offset_m"], delta=1.1e-8)

    def test_both_angles_from_committed_quaternions(self):
        ref = replay.verified(replay.CHECKPOINT, replay.CHECKPOINT_SHA)["runtime"]["body_state_26"][3:7]
        self.assertEqual(ref, self.data["reference_q"])
        for i, f in enumerate(self.frames):
            active = self.control["frames"][i]["body_state_26"][3:7]
            self.assertAlmostEqual(chord(active, ref), f["active_tilt_rad"], delta=1e-12)
            self.assertAlmostEqual(chord(f["lower_q"], ref), f["tilt_rad"], delta=3e-10)

    def test_original_supervisor_orientation_function(self):
        props = SimpleNamespace(**self.control["inputs"]["body"],
                                **self.control["initialization"]["derived"])
        scenario = SimpleNamespace(i21=SimpleNamespace(a5b=SimpleNamespace(body=props)),
                                   checkpoint=replay.verified(replay.CHECKPOINT, replay.CHECKPOINT_SHA))
        for i, f in enumerate(self.frames):
            state = self.control["frames"][i]["body_state_26"].copy()
            for q, key in ((state[3:7], "active_tilt_rad"), (f["lower_q"], "tilt_rad")):
                state[3:7] = q
                error, _ = transition._whole_orientation_error(scenario, tuple(state))
                self.assertAlmostEqual(math.hypot(*error), f[key], delta=3e-10)

    def test_committed_data_and_optional_local_trace(self):
        self.assertEqual(self.data["summary_sha256"], replay.SUMMARY_SHA)
        self.assertEqual(self.data["fixed_prefix_sha256"], replay.FIXED_PREFIX_SHA)
        self.assertEqual(replay.render(self.data).encode(), self.payload)
        if replay.TRACE.is_file():
            self.assertEqual(replay.render(replay.report(replay.TRACE)).encode(), self.payload)
