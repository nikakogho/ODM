from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import inspect
import json
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import integration_i2_supported_ascent_3d as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "integration_i2_supported_ascent_3d.json"
CANONICAL = ROOT / "results" / "integration_i2_supported_ascent" / "candidate_short_supported_ascent_3d"


class IntegrationI22CTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)

    def test_boundary_is_160_kg_short_supported_and_nonpredictive(self) -> None:
        self.assertAlmostEqual(self.s.i22b.i21.a5b.body.total_mass_kg, 160.0)
        self.assertLessEqual(self.s.commanded_rise_m, self.s.maximum_accepted_ascent_command_m)
        self.assertFalse(self.s.checkpoint["support_release_authorized"])
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        self.assertFalse(source["hardware_predictive"])

    def test_parent_checkpoint_import_is_field_exact_and_diagnostic_current(self) -> None:
        state, error = model._load_checkpoint_runtime(self.s)
        self.assertEqual(error, 0.0)
        self.assertAlmostEqual(state.time_s, float(self.s.checkpoint["absolute_time_s"]), places=12)
        lines = model._line_states(self.s, state)
        for side in ("left", "right"):
            self.assertAlmostEqual(
                float(lines[side]["tension"]),
                float(state.projectiles[side].last_tension_n),
                places=6,
            )

    def test_checkpoint_integrity_rejects_mutation(self) -> None:
        changed = deepcopy(self.s.checkpoint)
        changed["runtime"]["battery"]["soc"] -= 0.01
        self.assertNotEqual(changed["integrity_sha256"], model._checkpoint_integrity(changed))

    def test_stale_parent_runtime_diagnostic_is_rejected(self) -> None:
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        parent = deepcopy(self.s.checkpoint)
        parent["runtime"]["projectiles"]["left"]["last_tension_n"] -= 5.0
        parent["integrity_sha256"] = model._checkpoint_integrity(parent)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            changed_checkpoint = root / "i2_2b_checkpoint.json"
            changed_checkpoint.write_text(json.dumps(parent), encoding="utf-8")
            source["dependencies"] = {
                "i2_2b_scenario": str(self.s.i22b_scenario_path),
                "i2_2b_model": str(self.s.i22b_model_path),
                "i2_2b_checkpoint": str(changed_checkpoint),
            }
            copied = root / SCENARIO.name
            copied.write_text(json.dumps(source), encoding="utf-8")
            with self.assertRaisesRegex(model.IntegrationI22CError, "runtime tension diagnostic is stale"):
                model.load_scenario(copied)

    def test_imported_state_has_wall_support_no_ground_and_retained_receivers(self) -> None:
        state, _ = model._load_checkpoint_runtime(self.s)
        tensions = {side: float(row["tension"]) for side, row in model._line_states(self.s, state).items()}
        evaluation = model.i22b._evaluate(
            self.s.i22b, state, model.i22b._pack(state), model._context("I2_2C_VERIFY", tensions)
        )
        self.assertGreaterEqual(evaluation.wall.normal_n, self.s.minimum_wall_normal_n)
        self.assertLessEqual(evaluation.ground.normal_n, self.s.maximum_ground_normal_n)
        for side in ("left", "right"):
            seated, radial, margin = model.i22b._receiver_seated(self.s.i22b, side, state)
            self.assertTrue(seated)
            self.assertLess(radial, self.s.i22b.i21.a5b.retained_max_radial_offset_m)
            self.assertGreaterEqual(margin, self.s.minimum_receiver_stop_margin_rad)
            self.assertTrue(state.axes[side].clutch_locked)

    def test_body_state_is_advanced_only_by_rk4_not_position_assignment(self) -> None:
        source = inspect.getsource(model.simulate_case)
        self.assertIn("i22b._rk4_step", source)
        self.assertNotIn("state.body_state_26 =", source)

    def test_short_hold_closes_constraints_momentum_and_energy(self) -> None:
        short = replace(self.s, duration_s=0.30)
        result = model.simulate_case(short, short.cases[0])
        self.assertEqual(result.summary["checkpoint_import_max_abs_error"], 0.0)
        self.assertLess(result.summary["maximum_cable_transport_or_endpoint_residual"], 1e-8)
        self.assertLess(result.summary["maximum_linear_momentum_residual_n_s"], 1e-8)
        self.assertLess(result.summary["maximum_angular_momentum_residual_n_m_s"], 1e-5)
        self.assertLess(result.summary["maximum_mechanical_energy_residual_j"], 1e-3)

    def test_out_of_range_command_fault_brakes_without_releasing_support(self) -> None:
        short = replace(self.s, duration_s=3.2)
        case = next(row for row in short.cases if row.name == "excessive_ascent_command")
        result = model.simulate_case(short, case)
        self.assertEqual(result.summary["fault_code"], "COMMAND_RANGE_REJECTED")
        self.assertEqual(result.summary["terminal_state"], "I2_2C_FAULT_BRAKE_HELD")
        self.assertTrue(result.summary["holding_brakes_applied_at_terminal"])
        self.assertFalse(result.summary["support_release_occurred"])
        self.assertFalse(result.summary["ground_used_during_ascent"])

    def test_checkpoint_cannot_be_sealed_with_failed_gate(self) -> None:
        candidate = {"status": "I2_2C_SHORT_SUPPORTED_ASCENT_PASSED", "integrity_sha256": "bad"}
        self.assertIsNone(model.seal_checkpoint(candidate, {"a": True, "b": False}))

    def test_canonical_hashes_acceptance_and_checkpoint_are_current(self) -> None:
        summary_path = CANONICAL / "summary.json"
        if not summary_path.exists():
            self.skipTest("canonical I2-2C run has not been generated")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertTrue(all(summary["acceptance"].values()))
        checkpoint = json.loads((CANONICAL / "i2_2c_checkpoint.json").read_text(encoding="utf-8"))
        self.assertTrue(checkpoint["acceptance_evaluated"])
        self.assertEqual(checkpoint["integrity_sha256"], model._checkpoint_integrity(checkpoint))
        self.assertFalse(checkpoint["supports"]["ground_active"])
        self.assertTrue(checkpoint["supports"]["wall_contact_active"])
        for side in ("left", "right"):
            self.assertAlmostEqual(
                float(checkpoint["runtime"]["projectiles"][side]["last_tension_n"]),
                float(checkpoint["summary"][f"final_{side}_tension_n"]),
                places=9,
            )


if __name__ == "__main__":
    unittest.main()
