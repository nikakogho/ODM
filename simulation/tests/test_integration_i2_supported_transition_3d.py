from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import integration_i2_supported_transition_3d as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "integration_i2_supported_transition_3d.json"
CANONICAL = ROOT / "results" / "integration_i2_supported_transition" / "candidate_supported_transition_3d"


class IntegrationI22BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)

    def test_declared_boundary_is_160_kg_and_never_authorizes_release(self) -> None:
        self.assertAlmostEqual(self.s.i21.a5b.body.total_mass_kg, 160.0)
        self.assertFalse(self.s.checkpoint["support_release_authorized"])
        self.assertFalse(self.s.checkpoint["motion_authorized"])

    def test_sealed_checkpoint_import_is_field_exact(self) -> None:
        state, error = model._load_checkpoint_runtime(self.s)
        self.assertEqual(error, 0.0)
        self.assertAlmostEqual(state.time_s, float(self.s.checkpoint["time_s"]), places=12)
        self.assertTrue(all(state.axes[side].clutch_locked for side in ("left", "right")))

    def test_checkpoint_integrity_rejects_mutation(self) -> None:
        changed = deepcopy(self.s.checkpoint)
        changed["runtime"]["battery"]["soc"] -= 0.01
        self.assertNotEqual(changed["integrity_sha256"], model._checkpoint_integrity(changed))

    def test_initial_rhs_matches_sealed_i2_1_braced_rhs(self) -> None:
        state, _ = model._load_checkpoint_runtime(self.s)
        tensions = {
            side: model.a5b._line_state(
                self.s.i21.a5b, side, state.body_state_26, state.projectiles[side]
            )["tension"]
            for side in ("left", "right")
        }
        context = model.ControlContext("VERIFY", 1.0, tensions, 0.0, False, 0.0)
        current = model._evaluate(self.s, state, model._pack(state), context)
        parent = model.i21._evaluate(self.s.i21, state, model._pack(state))
        self.assertLess(max(abs(a - b) for a, b in zip(current.derivative[:26], parent.derivative[:26])), 1e-12)

    def test_retained_receiver_constraint_reaction_closes_projectile_force(self) -> None:
        state, _ = model._load_checkpoint_runtime(self.s)
        tensions = {side: 75.0 for side in ("left", "right")}
        evaluation = model._evaluate(
            self.s, state, model._pack(state),
            model.ControlContext("VERIFY", 1.0, tensions, 0.0, False, 0.0),
        )
        for side in ("left", "right"):
            line = evaluation.lines[side]
            gravity = (0.0, -self.s.i21.a5b.projectile_mass_kg * self.s.i21.a5b.gravity_m_per_s2, 0.0)
            residual = model.body3d.add(
                model.body3d.add(line["force_projectile"], gravity),
                evaluation.receiver_constraint_forces_n[side],
            )
            self.assertLess(model.body3d.norm(residual), 1e-12)

    def test_wall_contact_is_strictly_unilateral(self) -> None:
        kin = {"com": (0.0, 1.2, 0.0), "com_v": (0.0, 0.0, 3.0)}
        self.assertEqual(model._wall_normal(self.s, kin, True), (0.0, 0.0))
        kin = {
            "com": (0.0, 1.2, self.s.wall_plane_z_m - self.s.wall_standoff_m + 0.002),
            "com_v": (0.0, 0.0, 0.01),
        }
        normal, penetration = model._wall_normal(self.s, kin, True)
        self.assertAlmostEqual(penetration, 0.002, places=12)
        self.assertGreater(normal, 0.0)

    def test_near_wall_speed_caps_are_applied(self) -> None:
        far = model._desired_approach_speed(self.s, 0.0, 0.35)
        near = model._desired_approach_speed(
            self.s, self.s.wall_plane_z_m - self.s.wall_standoff_m - 0.20, 0.35
        )
        final = model._desired_approach_speed(
            self.s, self.s.wall_plane_z_m - self.s.wall_standoff_m - 0.02, 0.35
        )
        self.assertGreater(far, near)
        self.assertLessEqual(near, 0.05)
        self.assertLessEqual(final, 0.02)

    def test_short_sealed_hold_closes_transport_momentum_and_energy(self) -> None:
        short = replace(self.s, duration_s=0.30)
        result = model.simulate_case(short, short.cases[0])
        self.assertEqual(result.summary["checkpoint_import_max_abs_error"], 0.0)
        self.assertLess(result.summary["maximum_cable_transport_or_endpoint_residual"], 1e-8)
        self.assertLess(result.summary["maximum_linear_momentum_residual_n_s"], 1e-8)
        self.assertLess(result.summary["maximum_angular_momentum_residual_n_m_s"], 1e-5)
        self.assertLess(result.summary["maximum_mechanical_energy_residual_j"], 1e-4)

    def test_excessive_command_fault_is_rejected_and_support_retained(self) -> None:
        short = replace(self.s, duration_s=2.10)
        case = next(row for row in short.cases if row.name == "excessive_motion_command")
        result = model.simulate_case(short, case)
        self.assertEqual(result.summary["fault_code"], "COMMAND_RANGE_REJECTED")
        self.assertEqual(result.summary["terminal_state"], "I2_2B_FAULT_STOPPED")
        self.assertFalse(result.summary["support_release_occurred"])

    def test_support_feedback_loss_fault_is_coordinated(self) -> None:
        short = replace(self.s, duration_s=3.10)
        case = next(row for row in short.cases if row.name == "support_feedback_loss")
        result = model.simulate_case(short, case)
        self.assertEqual(result.summary["fault_code"], "SUPPORT_FEEDBACK_LOSS")
        self.assertEqual(result.events[-1]["event"], "coordinated_fault_stop_observation_complete")

    def test_checkpoint_cannot_be_sealed_with_one_failed_gate(self) -> None:
        candidate = {"status": "I2_2B_SUPPORTED_TRANSITION_PASSED", "integrity_sha256": "bad"}
        self.assertIsNone(model.seal_checkpoint(candidate, {"a": True, "b": False}))

    def test_canonical_hashes_acceptance_and_checkpoint_are_current(self) -> None:
        summary_path = CANONICAL / "summary.json"
        if not summary_path.exists():
            self.skipTest("canonical I2-2B run has not been generated")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertTrue(all(summary["acceptance"].values()))
        checkpoint = json.loads((CANONICAL / "i2_2b_checkpoint.json").read_text(encoding="utf-8"))
        self.assertTrue(checkpoint["acceptance_evaluated"])
        self.assertEqual(checkpoint["integrity_sha256"], model._checkpoint_integrity(checkpoint))
        for side in ("left", "right"):
            runtime = checkpoint["runtime"]["projectiles"][side]
            self.assertAlmostEqual(
                float(runtime["last_tension_n"]),
                float(checkpoint["summary"][f"final_{side}_tension_n"]),
                places=9,
            )
            self.assertAlmostEqual(float(runtime["last_payout_m_per_s"]), 0.0, places=9)


if __name__ == "__main__":
    unittest.main()
