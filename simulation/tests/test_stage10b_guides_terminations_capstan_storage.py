from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage10b_guides_terminations_capstan_storage as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "stage_10b_guides_terminations_capstan_storage.json"
CANONICAL = ROOT / "results" / "stage_10b" / "candidate_guided_capstan_storage_reintegration"


class Stage10BTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.audit, cls.acceptance = model.analyze(cls.s)

    def test_scope_remains_simulation_only_and_support_retained(self) -> None:
        raw = self.s.raw
        self.assertFalse(raw["hardware_predictive"])
        self.assertFalse(raw["motion_authorized"])
        self.assertFalse(raw["support_release_authorized"])

    def test_stage10a_and_stage09b3_dependencies_are_fresh(self) -> None:
        self.assertEqual(self.s.stage10a_checkpoint["integrity_sha256"], __import__("simulation.src.odm_sim.stage10a_flexible_cable_benchmarks", fromlist=["_integrity"])._integrity(self.s.stage10a_checkpoint))
        self.assertEqual(self.s.stage09b3_checkpoint["status"], "STAGE_09B3_CHANGED_GEOMETRY_SUPPORTED_MOTION_PASSED")

    def test_capstan_equation_matches_exponential_ratio(self) -> None:
        row = model.capstan_traction(1000, 100, 0.2, 1.5, 0.03, 0.2)
        self.assertAlmostEqual(row["traction_ratio_capacity"], math.exp(0.2 * 3 * math.pi), places=13)
        self.assertLessEqual(abs(row["power_identity_residual_w"]), 1e-12)

    def test_zero_friction_has_unit_traction_ratio(self) -> None:
        row = model.capstan_traction(100, 100, 0.0, 2, 0.03, 0)
        self.assertEqual(row["traction_ratio_capacity"], 1.0)
        self.assertTrue(row["sticks"])

    def test_more_wrap_or_friction_increases_capacity(self) -> None:
        low = model.capstan_traction(1000, 40, 0.08, 3, 0.03, 0.2)
        wrap = model.capstan_traction(1000, 40, 0.08, 6, 0.03, 0.2)
        friction = model.capstan_traction(1000, 40, 0.16, 3, 0.03, 0.2)
        self.assertGreater(wrap["high_tension_capacity_n"], low["high_tension_capacity_n"])
        self.assertGreater(friction["high_tension_capacity_n"], low["high_tension_capacity_n"])

    def test_low_friction_development_load_slips(self) -> None:
        self.assertFalse(self.audit["sensitivity_cases"]["low_capstan_friction"]["capstan"]["sticks"])
        self.assertTrue(self.audit["capstan"]["nominal"]["sticks"])

    def test_capstan_uses_constant_radius_not_storage_radius(self) -> None:
        cap_radius = float(self.s.raw["capstan"]["effective_radius_m"])
        storage_radius = self.audit["storage"]["helical"]["active_radius_m"]
        self.assertNotEqual(cap_radius, storage_radius)
        self.assertAlmostEqual(self.audit["capstan"]["nominal"]["capstan_load_torque_n_m"], (804.5 - 40.0) * cap_radius)

    def test_guide_frictionless_resultant_matches_two_tension_geometry(self) -> None:
        angle = math.radians(60)
        row = model.guide_contact(100, angle, 0.0, 0.05)
        self.assertAlmostEqual(row["resultant_load_n"], 2 * 100 * math.sin(angle / 2), places=12)

    def test_guide_support_reaction_closes(self) -> None:
        self.assertEqual(self.audit["guide"]["force_residual_n"], 0.0)
        self.assertGreater(self.audit["guide"]["outgoing_tension_n"], self.audit["guide"]["incoming_tension_n"])

    def test_guide_and_capstan_bend_ratios_clear_screen(self) -> None:
        diameter = float(self.s.raw["storage"]["cable_diameter_m"])
        self.assertTrue(self.s.raw["route"]["guide_groove_keeper_present"])
        self.assertGreaterEqual(2 * float(self.s.raw["route"]["guide_pitch_radius_m"]) / diameter, 10)
        self.assertGreaterEqual(2 * float(self.s.raw["capstan"]["effective_radius_m"]) / diameter, 10)

    def test_series_compliance_matches_hand_solution(self) -> None:
        row = model.series_termination(2.0, 2_000_000, 2_000_000, 0, 0, 1000)
        self.assertAlmostEqual(row["cable_stiffness_n_per_m"], 1_000_000)
        self.assertAlmostEqual(row["effective_series_stiffness_n_per_m"], 2_000_000 / 3)
        self.assertAlmostEqual(row["total_extension_m"], 0.0015)

    def test_softer_termination_increases_extension(self) -> None:
        soft = self.audit["sensitivity_cases"]["soft_termination"]["termination"]
        stiff = self.audit["sensitivity_cases"]["stiff_termination"]["termination"]
        self.assertGreater(soft["total_extension_m"], stiff["total_extension_m"])

    def test_nominal_termination_extension_is_bounded(self) -> None:
        self.assertLess(self.audit["termination"]["termination_extension_m"], 0.001)
        self.assertLessEqual(self.audit["termination"]["compliance_identity_residual_m_per_n"], 1e-15)

    def test_helical_storage_has_enough_capacity(self) -> None:
        helical = self.audit["storage"]["helical"]
        self.assertGreater(helical["capacity_m"], 25.0)
        self.assertEqual(helical["turns_per_layer"], 14)
        self.assertLess(helical["active_radius_m"], float(self.s.raw["storage"]["flange_radius_m"]))

    def test_helical_and_reduced_storage_agree(self) -> None:
        self.assertLess(self.audit["storage"]["capacity_relative_error"], 0.001)
        self.assertEqual(self.audit["storage"]["active_radius_difference_m"], 0.0)

    def test_storage_geometry_updates_from_json_dimensions(self) -> None:
        small = model.storage_geometry(0.02, 0.05, 0.05, 0.005, 1.1, 5.0, helical=True)
        large = model.storage_geometry(0.02, 0.08, 0.10, 0.005, 1.1, 5.0, helical=True)
        self.assertGreater(large["capacity_m"], small["capacity_m"])

    def test_fleet_angle_is_below_declared_screen(self) -> None:
        self.assertLess(self.audit["storage"]["fleet_angle_deg"], 1.0)
        self.assertGreater(model.fleet_angle_deg(0.08, 1.0), self.audit["storage"]["fleet_angle_deg"])

    def test_payout_energy_ledger_closes(self) -> None:
        row = self.audit["storage"]["payout_energy"]
        self.assertEqual(row["energy_residual_j"], 0.0)
        self.assertNotEqual(row["initial_angular_speed_rad_per_s"], row["final_angular_speed_rad_per_s"])

    def test_dynamic_impedance_mesh_converges_at_every_frequency(self) -> None:
        for frequency, rows in self.audit["dynamic_impedance"]["frequencies"].items():
            with self.subTest(frequency=frequency):
                self.assertLess(rows[-1]["discrete_vs_continuum_relative_error"], rows[0]["discrete_vs_continuum_relative_error"])
                self.assertLess(rows[-1]["discrete_vs_continuum_relative_error"], 2e-6)

    def test_static_dynamic_stiffness_reduces_to_series_springs(self) -> None:
        row = model.distributed_dynamic_stiffness(2, 2_000_000, 0.1, 1_000_000, 0, 128)
        expected = 1 / (2 / 2_000_000 + 1 / 1_000_000)
        self.assertAlmostEqual(row["continuum_stiffness_n_per_m"], expected)
        self.assertLess(row["discrete_vs_continuum_relative_error"], 1e-12)

    def test_reduced_impedance_is_accurate_at_motion_frequencies(self) -> None:
        row = self.audit["dynamic_impedance"]["frequencies"]["10.0"][-1]
        self.assertLess(row["reduced_vs_continuum_relative_error"], 1e-9)
        self.assertAlmostEqual(row["endpoint_effective_cable_mass_kg"], 0.01)

    def test_slack_pickup_has_zero_then_positive_tension(self) -> None:
        samples = self.audit["slack_pickup"]["samples"]
        self.assertEqual(samples[0]["fixed_end_tension_n"], 0.0)
        self.assertGreater(max(row["fixed_end_tension_n"] for row in samples), 0.0)

    def test_slack_pickup_exposes_wave_peak_and_settles_to_reduced_value(self) -> None:
        row = self.audit["slack_pickup"]
        self.assertGreater(row["maximum_high_fidelity_tension_n"], row["reduced_final_tension_n"])
        self.assertLess(row["final_mean_tension_relative_error"], 1e-4)

    def test_slack_pickup_energy_ledger_closes(self) -> None:
        row = self.audit["slack_pickup"]
        self.assertLess(row["energy_relative_residual"], 1e-4)
        self.assertAlmostEqual(row["boundary_work_j"], row["final_mechanical_energy_j"] + row["dissipated_energy_j"], delta=3e-5)

    def test_moving_reintegration_is_force_driven_and_completes(self) -> None:
        row = self.audit["supported_moving_reintegration"]
        self.assertTrue(row["completed"])
        self.assertEqual(row["fault_code"], "NONE")
        self.assertAlmostEqual(row["achieved_rise_m"], 0.5, delta=0.005)

    def test_moving_reintegration_retains_wall_without_ground_or_release(self) -> None:
        row = self.audit["supported_moving_reintegration"]
        self.assertGreater(row["minimum_wall_normal_during_motion_n"], 0.0)
        self.assertEqual(row["maximum_ground_normal_n"], 0.0)
        self.assertFalse(row["support_release_occurred"])
        self.assertTrue(row["holding_brakes_applied_at_terminal"])

    def test_moving_reintegration_change_is_small_but_not_zero(self) -> None:
        row = self.audit["supported_moving_reintegration"]
        self.assertNotEqual(row["peak_tension_change_fraction"], 0.0)
        self.assertLess(abs(row["peak_tension_change_fraction"]), 0.01)
        self.assertLess(abs(row["peak_current_change_fraction"]), 0.01)

    def test_distributed_mass_boundary_is_not_misrepresented(self) -> None:
        row = self.audit["supported_moving_reintegration"]
        self.assertFalse(row["distributed_mass_inside_26_state_integrator"])
        self.assertIn("low-frequency", row["boundary"])

    def test_six_sensitivity_cases_are_finite_and_directional(self) -> None:
        cases = self.audit["sensitivity_cases"]
        self.assertEqual(len(cases), 6)
        self.assertGreater(cases["high_capstan_friction"]["capstan"]["traction_margin"], cases["low_capstan_friction"]["capstan"]["traction_margin"])
        self.assertGreater(cases["guide_contamination"]["guide"]["outgoing_tension_n"], cases["dry_nominal"]["guide"]["outgoing_tension_n"])

    def test_invalid_geometry_and_physics_are_rejected(self) -> None:
        calls = [
            lambda: model.capstan_traction(10, 20, 0.1, 1, 0.03, 0),
            lambda: model.guide_contact(10, 1, -0.1, 0.03),
            lambda: model.series_termination(0, 1, 1, 0, 0, 0),
            lambda: model.storage_geometry(0.02, 0.021, 0.01, 0.005, 1.1, 0, helical=True),
            lambda: model.storage_geometry(0.02, 0.04, 0.02, 0.005, 1.1, 100, helical=True),
            lambda: model.distributed_dynamic_stiffness(1, 1, 1, 1, 1, 1),
        ]
        for call in calls:
            with self.subTest(call=call):
                with self.assertRaises(model.Stage10BError):
                    call()

    def test_json_only_storage_change_needs_no_source_edit(self) -> None:
        raw = deepcopy(self.s.raw)
        raw["storage"]["usable_width_m"] = 0.10
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scenario.json"
            for key in raw["dependencies"]:
                raw["dependencies"][key] = str(model._resolve(self.s.raw["dependencies"][key]))
            path.write_text(json.dumps(raw), encoding="utf-8")
            changed = model.load_scenario(path)
            self.assertEqual(changed.raw["storage"]["usable_width_m"], 0.10)

    def test_all_declared_acceptance_checks_pass(self) -> None:
        self.assertEqual(len(self.acceptance), 18)
        self.assertTrue(all(self.acceptance.values()), [key for key, value in self.acceptance.items() if not value])

    def test_failed_gate_cannot_seal_checkpoint(self) -> None:
        failed = dict(self.acceptance)
        failed[next(iter(failed))] = False
        self.assertIsNone(model.seal_checkpoint(self.s, self.audit, failed))

    def test_checkpoint_integrity_detects_tampering(self) -> None:
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        self.assertIsNotNone(checkpoint)
        assert checkpoint is not None
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        checkpoint["boundary_summary"]["fleet_angle_deg"] += 1
        self.assertNotEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))

    def test_canonical_artifacts_match_current_sources(self) -> None:
        summary = json.loads((CANONICAL / "summary.json").read_text(encoding="utf-8"))
        checkpoint = json.loads((CANONICAL / "stage_10b_checkpoint.json").read_text(encoding="utf-8"))
        sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(summary["scenario_sha256"], sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], sha(Path(model.__file__).resolve()))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertTrue(all(summary["acceptance"].values()))


if __name__ == "__main__":
    unittest.main()
