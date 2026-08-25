from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import anchor_a5b_continuous_capture_3d as a5b
from simulation.src.odm_sim import integration_i2_supported_ascent_3d as i22c
from simulation.src.odm_sim import stage08a_multibody_3d as body3d
from simulation.src.odm_sim import stage09b3_changed_geometry_motion_3d as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "stage_09b3_changed_geometry_motion_3d.json"
CANONICAL = ROOT / "results" / "stage_09b3" / "candidate_changed_yoke_supported_motion_3d"


class Stage09B3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.bundle = model.build_dynamic_bundle(cls.s)
        case = next(row for row in cls.bundle.dynamic.cases if row.name == "nominal_short_supported_ascent")
        cls.nominal = model._run_case(
            cls.bundle.dynamic, case, cls.bundle.cable_eyes_lower_local_m,
            cls.bundle.settled_state,
        )

    def test_boundary_is_simulation_only_and_support_retained(self) -> None:
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        self.assertFalse(source["hardware_predictive"])
        self.assertFalse(source["motion_authorized"])
        self.assertFalse(source["support_release_authorized"])
        self.assertFalse(self.s.stage09b2_checkpoint["support_release_authorized"])

    def test_upstream_checkpoint_chain_still_loads_after_stage_local_boundary(self) -> None:
        self.assertEqual(self.s.stage09b2_checkpoint["status"], "STAGE_09B2_STATIC_YOKE_HARDWARE_SCREEN_PASSED")
        self.assertTrue(all(self.s.stage09b2_checkpoint["acceptance"].values()))
        self.assertTrue(all(self.s.baseline_checkpoint["acceptance"].values()))

    def test_mass_ledger_keeps_120_plus_40_equal_to_160(self) -> None:
        mass = self.bundle.mass_properties
        self.assertAlmostEqual(self.s.maximum_person_mass_kg, 120.0)
        self.assertAlmostEqual(self.s.carried_system_mass_kg, 40.0)
        self.assertAlmostEqual(mass["aggregate_total_mass_kg"], 160.0, places=12)
        self.assertLess(mass["mass_kg"], self.s.carried_lower_kg)
        self.assertAlmostEqual(
            mass["mass_kg"] + mass["residual_lower_carried_equipment_mass_kg"],
            self.s.carried_lower_kg, places=12,
        )

    def test_nominal_yoke_mass_matches_stage09b2_exactly(self) -> None:
        mass = self.bundle.mass_properties
        self.assertEqual(mass["mass_error_from_scaled_nominal_kg"], 0.0)
        self.assertAlmostEqual(
            mass["mass_kg"],
            self.s.stage09b2_checkpoint["hardware_summary"]["estimated_modeled_hardware_mass_kg"],
            places=12,
        )

    def test_yoke_inertia_is_positive_and_products_are_explicit(self) -> None:
        mass = self.bundle.mass_properties
        self.assertTrue(all(value > 0.0 for value in mass["diagonal_inertia_kg_m2"]))
        self.assertGreater(mass["maximum_product_of_inertia_kg_m2"], 0.0)
        self.assertLess(mass["discarded_product_inertia_ratio"], 0.01)
        self.assertEqual(mass["component_count"], 46)

    def test_body_com_and_joint_are_rebased_without_opening_constraint(self) -> None:
        shift = self.bundle.mass_properties["lower_com_shift_local_m"]
        self.assertGreater(body3d.norm(tuple(shift)), 0.02)
        state = self.bundle.reconstructed_state
        kin = body3d._kinematics(self.bundle.dynamic.i22b.i21.a5b.body, state.body_state_26)
        self.assertLess(body3d.norm(body3d.sub(kin["pjl"], kin["pju"])), 1e-10)

    def test_physical_eye_boundary_applies_all_cable_force_to_lower_body(self) -> None:
        dynamic, state = self.bundle.dynamic, self.bundle.settled_state
        original = a5b._line_state
        with model._physical_boundary(dynamic, self.bundle.cable_eyes_lower_local_m, state):
            lines = i22c._line_states(dynamic, state)
            for row in lines.values():
                self.assertEqual(row["harness_boundary"], "stage09_physical_pelvic_yoke_eye")
                self.assertEqual(row["upper_force"], (0.0, 0.0, 0.0))
                self.assertLess(body3d.norm(body3d.add(row["lower_force"], row["force_projectile"])), 1e-12)
        self.assertIs(a5b._line_state, original)

    def test_old_virtual_connector_is_not_mutated(self) -> None:
        old_state, _ = i22c._load_checkpoint_runtime(self.s.baseline)
        old = i22c._line_states(self.s.baseline, old_state)["left"]
        self.assertNotEqual(old["upper_force"], (0.0, 0.0, 0.0))
        self.assertNotIn("harness_boundary", old)

    def test_reconstruction_is_not_field_exact_continuation(self) -> None:
        row = self.bundle.reconstruction
        self.assertFalse(row["old_motion_field_exact_continuation_used"])
        self.assertEqual(row["source_pose"], "sealed I2-2B pre-ascent pose")
        self.assertGreater(row["absolute_time_after_settle_s"], row["absolute_time_before_settle_s"])

    def test_cable_eyes_reconstruct_exactly_at_355mm_halfspan(self) -> None:
        self.assertAlmostEqual(self.bundle.geometry_local["halfspan_m"], 0.355, places=12)
        self.assertEqual(self.bundle.reconstruction["cable_eye_local_reconstruction_error_m"], 0.0)
        left, right = self.bundle.cable_eyes_lower_local_m
        self.assertAlmostEqual(right[0] - left[0], 0.710, places=10)

    def test_infinitesimal_step_is_converged(self) -> None:
        row = self.bundle.reconstruction["infinitesimal"]
        self.assertLess(row["full_vs_two_half_step_max_state_difference"], 1e-12)
        self.assertLess(row["initial_joint_position_gap_m"], 1e-10)

    def test_supported_rebuild_settles_before_motion(self) -> None:
        settle = self.bundle.settle
        self.assertLess(settle["com_displacement_m"], 0.01)
        self.assertLess(settle["final_com_speed_m_per_s"], 1e-4)
        self.assertLess(settle["final_maximum_segment_angular_speed_rad_per_s"], 1e-3)
        self.assertLess(settle["maximum_joint_position_gap_m"], 1e-10)

    def test_nominal_changed_geometry_motion_completes(self) -> None:
        row = self.nominal.summary
        self.assertTrue(row["completed"])
        self.assertEqual(row["fault_code"], "NONE")
        self.assertEqual(row["terminal_state"], "I2_2C_SHORT_SUPPORTED_ASCENT_COMPLETE")
        self.assertLess(row["final_rise_error_m"], 0.01)
        self.assertTrue(row["holding_brakes_applied_at_terminal"])

    def test_nominal_retains_wall_rejects_ground_and_never_releases_support(self) -> None:
        row = self.nominal.summary
        self.assertGreater(row["minimum_wall_normal_during_motion_n"], 20.0)
        self.assertEqual(row["maximum_ground_normal_n"], 0.0)
        self.assertFalse(row["ground_used_during_ascent"])
        self.assertFalse(row["support_release_occurred"])

    def test_nominal_force_energy_and_constraint_ledgers_close(self) -> None:
        row = self.nominal.summary
        self.assertLess(row["maximum_joint_position_gap_m"], 1e-10)
        self.assertLess(row["maximum_cable_transport_or_endpoint_residual"], 1e-8)
        self.assertLess(row["maximum_linear_momentum_residual_n_s"], 1e-8)
        self.assertLess(row["maximum_angular_momentum_residual_n_m_s"], 1e-6)
        self.assertLess(row["maximum_mechanical_energy_residual_j"], 1.0)

    def test_checkpoint_cannot_be_sealed_if_any_gate_fails(self) -> None:
        self.assertIsNone(model.seal_checkpoint(self.s, {}, {"a": True, "b": False}, self.nominal))

    def test_invalid_mass_ledger_is_rejected(self) -> None:
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        source["mass_accounting"]["carried_upper_allocation"]["value"] = 21.0
        source["dependencies"] = {
            "stage_09b2_scenario": str(self.s.stage09b2_scenario_path),
            "stage_09b2_model": str(self.s.stage09b2_model_path),
            "stage_09b2_checkpoint": str(self.s.stage09b2_checkpoint_path),
            "baseline_motion_scenario": str(self.s.baseline_scenario_path),
            "baseline_motion_model": str(self.s.baseline_model_path),
            "baseline_motion_checkpoint": str(self.s.baseline_checkpoint_path),
            "baseline_motion_summary": str(self.s.baseline_summary_path),
        }
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "invalid.json"
            path.write_text(json.dumps(source), encoding="utf-8")
            with self.assertRaisesRegex(model.Stage09B3Error, "carried-system mass allocations"):
                model.load_scenario(path)

    def test_canonical_campaign_checkpoint_and_hashes_are_current(self) -> None:
        summary_path = CANONICAL / "summary.json"
        if not summary_path.exists():
            self.skipTest("canonical Stage 9B-3 run has not been generated")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertTrue(all(summary["acceptance"].values()))
        self.assertEqual(len(summary["audit"]["fault_cases"]), 7)
        self.assertEqual(len(summary["audit"]["sensitivity_cases"]), 5)
        checkpoint = json.loads((CANONICAL / "stage_09b3_checkpoint.json").read_text(encoding="utf-8"))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertTrue(checkpoint["simulation_motion_revalidated_for_this_boundary"])
        self.assertFalse(checkpoint["motion_authorized"])
        self.assertFalse(checkpoint["support_release_authorized"])


if __name__ == "__main__":
    unittest.main()
