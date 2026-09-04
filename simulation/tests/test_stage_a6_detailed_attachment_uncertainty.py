from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage_a6_detailed_attachment_uncertainty as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "stage_a6_detailed_attachment_uncertainty.json"
CANONICAL = ROOT / "results" / "stage_a6" / "candidate_detailed_attachment_uncertainty"


class StageA6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.audit, cls.acceptance = model.analyze(cls.s)

    def test_scope_is_nonpredictive_and_does_not_advance_timeline(self) -> None:
        self.assertFalse(self.s.raw["hardware_predictive"])
        self.assertFalse(self.s.raw["motion_authorized"])
        self.assertFalse(self.s.raw["support_release_authorized"])
        self.assertFalse(self.audit["boundary"]["continuous_timeline_advanced"])

    def test_a5b_dependency_hashes_and_snapshot_integrity_are_fresh(self) -> None:
        self.assertEqual(self.s.a5b_snapshot["integrity_sha256"], model._integrity(self.s.a5b_snapshot))
        self.assertEqual(self.s.a5b_snapshot["status"], "READY_FOR_I2_SNAPSHOT")
        self.assertTrue(self.audit["dependency"]["a5b_imported_geometry_field_exact"])
        first_contact = next(row for row in self.s.a5b_nominal_history if row["left"]["state"] == "RECEIVER_CONTACT")
        self.assertEqual(first_contact["left"]["velocity_m_per_s"][2], self.s.imported["normal_approach_speed_m_per_s"])

    def test_series_hertz_reduction_matches_equal_components(self) -> None:
        # Two equal Hertz components each deflect delta; total deflection is 2 delta.
        k = model.effective_hertz_coefficient([1_000_000.0, 1_000_000.0])
        self.assertAlmostEqual(k, 1_000_000.0 / 2.0 ** 1.5, places=8)

    def test_layer_force_identity_closes(self) -> None:
        row = self.audit["nominal"]["wall_layers"]
        self.assertLessEqual(abs(row["force_identity_residual_n"]), 1e-8)
        self.assertAlmostEqual(sum(x["deflection_m"] for x in row["components"]), row["total_deflection_m"], places=14)

    def test_zero_damping_reference_is_elastic(self) -> None:
        row = self.audit["zero_damping_elastic_reference"]
        self.assertAlmostEqual(row["coefficient_of_restitution"], 1.0, places=6)
        self.assertLess(row["energy_relative_residual"], 1e-8)

    def test_nominal_energy_and_momentum_ledgers_close(self) -> None:
        row = self.audit["nominal"]["contact"]
        self.assertLess(row["energy_relative_residual"], 1e-8)
        self.assertLess(row["momentum_relative_residual"], 1e-12)
        self.assertAlmostEqual(row["normal_impulse_n_s"], float(self.s.imported["projectile_mass_kg"]) * (float(self.s.imported["normal_approach_speed_m_per_s"]) - row["separation_velocity_m_per_s"]), places=10)

    def test_nominal_contact_refines_under_half_timestep(self) -> None:
        self.assertLess(self.audit["time_refinement"]["peak_force_change_fraction"], 1e-6)
        self.assertLess(self.audit["time_refinement"]["penetration_change_fraction"], 1e-6)

    def test_speed_reduction_is_benchmarked_not_assumed(self) -> None:
        rows = self.audit["speed_reduction_benchmark"]
        self.assertEqual(len(rows), 7)
        self.assertLess(max(x["peak_force_relative_error"] for x in rows), 0.03)
        self.assertLess(max(x["contact_time_relative_error"] for x in rows), 0.01)

    def test_hertz_peak_force_increases_with_impact_speed(self) -> None:
        forces = [x["detailed_peak_force_n"] for x in self.audit["speed_reduction_benchmark"]]
        self.assertEqual(forces, sorted(forces))

    def test_geometry_screen_is_symmetric_in_lateral_offset(self) -> None:
        target = self.s.target
        left = model.geometry_screen(target, lateral_m=-0.03, vertical_m=0, alignment_deg=5, incidence_deg=5, speed_m_per_s=10)
        right = model.geometry_screen(target, lateral_m=0.03, vertical_m=0, alignment_deg=5, incidence_deg=5, speed_m_per_s=10)
        self.assertEqual(left, right)

    def test_exact_lip_boundary_is_eligible_and_marginal(self) -> None:
        limit = float(self.s.target["throat_half_width_m"]) - float(self.s.target["projectile_head_radius_m"])
        row = model.geometry_screen(self.s.target, lateral_m=limit, vertical_m=0, alignment_deg=0, incidence_deg=0, speed_m_per_s=10)
        self.assertTrue(row["eligible"])
        self.assertTrue(row["marginal"])

    def test_beyond_lip_is_geometry_miss(self) -> None:
        self.assertEqual(self.audit["cases"]["outside_right_lip"]["classification"], "GEOMETRY_MISS")

    def test_alignment_and_incidence_are_independent_miss_gates(self) -> None:
        self.assertEqual(self.audit["cases"]["alignment_outside_gate"]["classification"], "GEOMETRY_MISS")
        self.assertEqual(self.audit["cases"]["incidence_outside_gate"]["classification"], "GEOMETRY_MISS")

    def test_speed_window_has_both_low_and_high_misses(self) -> None:
        self.assertEqual(self.audit["cases"]["below_speed_gate"]["classification"], "SPEED_WINDOW_MISS")
        self.assertEqual(self.audit["cases"]["above_speed_gate"]["classification"], "SPEED_WINDOW_MISS")

    def test_near_lip_case_is_not_mislabeled_robust(self) -> None:
        self.assertEqual(self.audit["cases"]["near_left_lip_marginal"]["classification"], "MARGINAL_RETAINED")

    def test_nominal_is_retained_and_within_contact_screens(self) -> None:
        row = self.audit["nominal"]
        self.assertEqual(row["classification"], "CAPTURED_RETAINED")
        self.assertTrue(row["material_screen_passed"])
        self.assertTrue(row["keeper"]["timely"])

    def test_late_keeper_bounces_without_false_capture(self) -> None:
        row = self.audit["cases"]["slow_keeper_bounce"]
        self.assertEqual(row["classification"], "BOUNCE_NO_CAPTURE")
        self.assertFalse(row["retained"])

    def test_weak_keeper_pulls_out(self) -> None:
        row = self.audit["cases"]["weak_keeper_pullout"]
        self.assertEqual(row["classification"], "PULLOUT")
        self.assertFalse(row["keeper"]["retention_passed"])

    def test_high_energy_and_soft_wall_cases_trip_damage_screen(self) -> None:
        self.assertEqual(self.audit["cases"]["high_energy_damage_screen"]["classification"], "DAMAGE_SCREEN")
        self.assertEqual(self.audit["cases"]["soft_wall_damage_screen"]["classification"], "DAMAGE_SCREEN")

    def test_stiffer_wall_increases_peak_force(self) -> None:
        self.assertGreater(self.audit["cases"]["stiff_wall_peak_force"]["contact"]["peak_force_n"], self.audit["nominal"]["contact"]["peak_force_n"])

    def test_keeper_capacity_degrades_monotonically_with_cycles(self) -> None:
        values = [model.degraded_keeper_capacity(self.s.keeper, cycles) for cycles in (0, 100, 1000, 10000)]
        self.assertEqual(values, sorted(values, reverse=True))

    def test_development_capacity_factor_and_proof_deflection_pass(self) -> None:
        keeper = self.audit["nominal"]["keeper"]
        self.assertGreaterEqual(keeper["development_capacity_factor"], float(self.s.keeper["required_development_capacity_factor"]))
        self.assertLessEqual(keeper["proof_deflection_m"], float(self.s.keeper["maximum_proof_deflection_m"]))

    def test_grid_campaign_count_and_classification_sum_close(self) -> None:
        row = self.audit["uncertainty"]
        self.assertEqual(row["grid_total"], 2835)
        self.assertEqual(sum(row["grid_counts"].values()), row["grid_total"])

    def test_halton_campaign_count_and_classification_sum_close(self) -> None:
        row = self.audit["uncertainty"]
        self.assertEqual(row["halton_total"], 4096)
        self.assertEqual(sum(row["halton_counts"].values()), row["halton_total"])
        self.assertGreater(row["halton_retained_fraction"], 0)
        self.assertLess(row["halton_retained_fraction"], 1)

    def test_uncertainty_campaign_exposes_at_least_five_outcomes(self) -> None:
        labels = set(self.audit["uncertainty"]["grid_counts"]) | set(self.audit["uncertainty"]["halton_counts"])
        self.assertGreaterEqual(len(labels), 5)

    def test_halton_campaign_is_deterministic(self) -> None:
        again = model.uncertainty_campaign(self.s, self.audit["nominal"]["contact"])
        self.assertEqual(self.audit["uncertainty"], again)

    def test_all_27_material_sensitivities_are_finite(self) -> None:
        rows = self.audit["material_sensitivity"]
        self.assertEqual(len(rows), 27)
        self.assertTrue(all(math.isfinite(value) for row in rows.values() for value in row.values()))

    def test_material_stiffness_changes_penetration(self) -> None:
        soft = self.audit["material_sensitivity"]["target_0.8_wall_0.8_damping_1.0"]
        stiff = self.audit["material_sensitivity"]["target_1.2_wall_1.2_damping_1.0"]
        self.assertGreater(soft["peak_penetration_m"], stiff["peak_penetration_m"])

    def test_mirror_case_has_identical_scalar_contact(self) -> None:
        self.assertLessEqual(self.audit["mirror_scalar_error"], 1e-12)

    def test_invalid_hertz_and_geometry_inputs_are_rejected(self) -> None:
        for values in ([], [0.0], [math.nan], [-1.0]):
            with self.assertRaises(model.StageA6Error):
                model.effective_hertz_coefficient(values)
        with self.assertRaises(model.StageA6Error):
            model.geometry_screen(self.s.target, lateral_m=math.nan, vertical_m=0, alignment_deg=0, incidence_deg=0, speed_m_per_s=10)

    def test_invalid_contact_integrator_inputs_are_rejected(self) -> None:
        with self.assertRaises(model.StageA6Error):
            model.simulate_contact(mass_kg=0, approach_speed_m_per_s=1, hertz_coefficient=1, damping=0, dt_s=1e-4, maximum_duration_s=1)
        with self.assertRaises(model.StageA6Error):
            model.simulate_contact(mass_kg=1, approach_speed_m_per_s=1, hertz_coefficient=1, damping=-1, dt_s=1e-4, maximum_duration_s=1)

    def test_json_only_target_geometry_change_propagates(self) -> None:
        raw = deepcopy(self.s.raw)
        raw["candidate_target"]["throat_half_width_m"] = 0.04
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scenario.json"
            # Dependencies resolve relative to simulation root, so use absolute paths in the temporary copy.
            raw["dependencies"] = {name: str(path_) for name, path_ in self.s.dependency_paths.items()}
            path.write_text(json.dumps(raw), encoding="utf-8")
            changed = model.load_scenario(path)
            case = model.evaluate_case(changed, "changed", {})
        self.assertLess(case["geometry"]["lateral_clearance_m"], self.audit["nominal"]["geometry"]["lateral_clearance_m"])

    def test_all_acceptance_gates_pass(self) -> None:
        self.assertEqual(len(self.acceptance), 19)
        self.assertTrue(all(self.acceptance.values()), [name for name, passed in self.acceptance.items() if not passed])

    def test_failed_gate_cannot_seal_checkpoint(self) -> None:
        failed = dict(self.acceptance)
        failed[next(iter(failed))] = False
        self.assertIsNone(model.seal_checkpoint(self.s, self.audit, failed))

    def test_checkpoint_integrity_detects_tampering(self) -> None:
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        self.assertIsNotNone(checkpoint)
        assert checkpoint is not None
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        checkpoint["boundary_summary"]["nominal_peak_force_n"] += 1
        self.assertNotEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))

    def test_canonical_artifacts_match_current_sources(self) -> None:
        summary = json.loads((CANONICAL / "summary.json").read_text(encoding="utf-8"))
        checkpoint = json.loads((CANONICAL / "stage_a6_checkpoint.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertTrue(all(summary["acceptance"].values()))


if __name__ == "__main__":
    unittest.main()
