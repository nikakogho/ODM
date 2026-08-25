from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage09b0_strap_contact_benchmarks as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "stage_09b0_strap_contact_benchmarks.json"
CANONICAL = ROOT / "results" / "stage_09b0" / "candidate_component_benchmarks"


class Stage09B0StrapContactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.audit, cls.acceptance = model.analyze(cls.s)

    def test_boundary_imports_stage09a_without_motion_or_support_release(self) -> None:
        self.assertFalse(self.s.checkpoint["motion_authorized"])
        self.assertFalse(self.s.checkpoint["support_release_authorized"])
        self.assertFalse(self.audit["runtime_state_changed"])
        self.assertFalse(self.audit["parent_stage09a_state_advanced"])
        self.assertEqual(self.audit["stage09a_checkpoint_import_error"], 0.0)

    def test_every_measurement_resolves_to_declared_provenance(self) -> None:
        self.assertGreater(self.s.measurement_count, 0)
        self.assertEqual(sum(self.s.measurement_source_counts.values()), self.s.measurement_count)
        self.assertTrue(set(self.s.measurement_source_counts) <= set(self.s.sources))

    def test_unilateral_element_never_pushes(self) -> None:
        args = (self.s.axial_rigidity_n, self.s.reference_length_m, self.s.axial_damping_n_s_per_m)
        self.assertEqual(model.unilateral_strap_force_n(*args, -0.01, 100.0), 0.0)
        self.assertEqual(model.unilateral_strap_force_n(*args, 0.0, 100.0), 0.0)
        self.assertGreater(model.unilateral_strap_force_n(*args, 0.01, 0.0), 0.0)

    def test_static_extension_matches_hand_solution_and_scales_with_ea(self) -> None:
        target = self.audit["target_load_n"]
        expected = target * self.s.reference_length_m / self.s.axial_rigidity_n
        self.assertAlmostEqual(self.audit["static"]["analytic_extension_m"], expected, places=15)
        stiffer = replace(self.s, axial_rigidity_n=2.0 * self.s.axial_rigidity_n)
        changed, _ = model.analyze(stiffer)
        self.assertAlmostEqual(changed["static"]["analytic_extension_m"], 0.5 * expected, places=15)

    def test_dynamic_benchmark_settles_and_closes_energy(self) -> None:
        row = self.audit["dynamic"]
        self.assertLess(row["final_extension_error_m"], 1e-5)
        self.assertLess(abs(row["final_speed_m_per_s"]), 5e-5)
        self.assertLess(row["maximum_energy_residual_j"], 0.002)
        self.assertGreater(row["maximum_tension_n"], row["target_load_n"])

    def test_zero_dynamic_load_remains_exactly_at_rest(self) -> None:
        row = model.simulate_dynamic_strap(self.s, 0.0)
        self.assertEqual(row["final_extension_m"], 0.0)
        self.assertEqual(row["final_speed_m_per_s"], 0.0)
        self.assertEqual(row["maximum_energy_residual_j"], 0.0)

    def test_dynamic_half_step_refinement_is_small(self) -> None:
        self.assertLess(self.audit["convergence"]["final_extension_difference_m"], 1e-6)

    def test_parallel_branches_match_equal_slack_and_stiffness_solutions(self) -> None:
        rows = self.audit["parallel_load_sharing"]
        target = self.audit["target_load_n"]
        self.assertAlmostEqual(rows["equal_branches"]["branch_forces_n"][0], 0.5 * target, places=10)
        self.assertAlmostEqual(rows["equal_branches"]["branch_forces_n"][1], 0.5 * target, places=10)
        self.assertAlmostEqual(rows["right_half_stiffness"]["branch_forces_n"][0], 2.0 * target / 3.0, places=10)
        self.assertAlmostEqual(rows["right_half_stiffness"]["branch_forces_n"][1], target / 3.0, places=10)

    def test_parallel_slack_is_unilateral_and_all_cases_close(self) -> None:
        rows = self.audit["parallel_load_sharing"]
        self.assertGreater(rows["right_2mm_loose"]["branch_forces_n"][0], rows["right_2mm_loose"]["branch_forces_n"][1])
        self.assertEqual(rows["right_10mm_loose"]["branch_forces_n"][1], 0.0)
        for row in rows.values():
            self.assertLess(row["force_closure_n"], 1e-9)
            self.assertGreaterEqual(min(row["branch_forces_n"]), 0.0)

    def test_parallel_solver_stress_grid_closes(self) -> None:
        for load in (0.0, 1.0, 100.0, self.audit["target_load_n"], 2000.0):
            for slack in (0.0, 0.001, 0.010, 0.050):
                row = model.solve_parallel_load_sharing(load, (2e5, 1.3e5, 0.8e5), (0.0, slack, 2.0 * slack))
                self.assertLess(row["force_closure_n"], 1e-9)
                self.assertGreaterEqual(min(row["branch_forces_n"]), 0.0)

    def test_naive_direct_two_branch_mapping_is_correctly_rejected(self) -> None:
        rows = self.audit["direct_two_branch_bridle_feasibility"]
        self.assertEqual(set(rows), {"left", "right"})
        for row in rows.values():
            self.assertGreater(row["relative_residual"], self.s.gates["maximum_feasible_direct_bridle_relative_residual"])
            self.assertGreaterEqual(row["best_upper_tension_n"], 0.0)
            self.assertGreaterEqual(row["best_lower_tension_n"], 0.0)

    def test_direct_two_branch_solver_accepts_a_hand_solvable_collinear_case(self) -> None:
        row = model.direct_two_branch_feasibility(
            (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0), (0.0, 100.0, 0.0)
        )
        self.assertLess(row["relative_residual"], 1e-12)
        self.assertAlmostEqual(row["best_lower_tension_n"], 100.0, places=12)

    def test_friction_wrap_matches_exponential_boundary(self) -> None:
        rows = self.audit["friction_wrap"]
        self.assertEqual(rows["stick_case"]["state"], "STICK")
        self.assertEqual(rows["slip_case"]["state"], "SLIP")
        self.assertEqual(rows["zero_friction_case"]["capacity_high_n"], self.s.slip_tail_tension_n)
        expected = self.s.stick_tail_tension_n * math.exp(self.s.friction_coefficient * self.s.friction_wrap_rad)
        self.assertAlmostEqual(rows["stick_case"]["capacity_high_n"], expected, places=12)

    def test_contact_pressure_resultant_and_radius_scaling(self) -> None:
        target = self.audit["target_load_n"]
        row = model.circular_contact(self.s, target, self.s.mesh_counts[-1])
        self.assertLess(row["resultant_relative_error"], 1e-5)
        larger = model.circular_contact(replace(self.s, contact_radius_m=2.0 * self.s.contact_radius_m), target, self.s.mesh_counts[-1])
        self.assertAlmostEqual(larger["pressure_pa"], 0.5 * row["pressure_pa"], places=10)
        self.assertAlmostEqual(larger["analytic_resultant_n"][0], row["analytic_resultant_n"][0], places=10)

    def test_contact_mesh_refines_second_order_and_rotates_covariantly(self) -> None:
        ratios = self.audit["contact"]["refinement_error_ratios"]
        self.assertTrue(all(3.5 <= ratio <= 4.5 for ratio in ratios))
        self.assertLess(self.audit["contact"]["rotation_covariance_error_n"], 1e-9)

    def test_pressure_has_no_human_acceptance_threshold(self) -> None:
        self.assertIn("descriptive", self.audit["contact"]["pressure_semantics"])
        self.assertIn("no_injury", self.audit["contact"]["pressure_semantics"])
        self.assertFalse(any("pressure" in name and "identity" not in name for name in self.s.gates))

    def test_invalid_parameters_provenance_mesh_and_semantics_are_rejected(self) -> None:
        with self.assertRaises(model.Stage09B0Error):
            model.unilateral_strap_force_n(0.0, 1.0, 0.0, 0.1, 0.0)
        with self.assertRaises(model.Stage09B0Error):
            model.solve_parallel_load_sharing(1.0, (1.0,), (0.0, 1.0))
        with self.assertRaises(model.Stage09B0Error):
            model.friction_wrap_transfer(1.0, 1.0, -0.1, 1.0)
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        source["dependencies"] = {
            "stage_09a_scenario": str(self.s.stage09a_scenario_path),
            "stage_09a_model": str(self.s.stage09a_model_path),
            "stage_09a_checkpoint": str(self.s.checkpoint_path),
        }
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.json"
            changed = deepcopy(source)
            changed["webbing"]["width"]["source"] = "unknown"
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaisesRegex(model.Stage09B0Error, "unknown source"):
                model.load_scenario(path)
            changed = deepcopy(source)
            changed["circular_contact_benchmark"]["mesh_segment_counts"] = [8, 7, 16]
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaisesRegex(model.Stage09B0Error, "strictly increasing"):
                model.load_scenario(path)
            changed = deepcopy(source)
            changed["circular_contact_benchmark"]["pressure_output_semantics"] = "safe_pressure"
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaisesRegex(model.Stage09B0Error, "prohibit an injury criterion"):
                model.load_scenario(path)

    def test_failed_gate_cannot_seal_and_passed_gate_is_integrity_hashed(self) -> None:
        failed = dict(self.acceptance)
        failed[next(iter(failed))] = False
        self.assertIsNone(model.seal_checkpoint(self.s, self.audit, failed))
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        self.assertIsNotNone(checkpoint)
        assert checkpoint is not None
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertEqual(checkpoint["runtime"], self.s.checkpoint["runtime"])

    def test_all_acceptance_and_canonical_artifacts_are_current(self) -> None:
        self.assertTrue(all(self.acceptance.values()))
        if not (CANONICAL / "summary.json").exists():
            self.skipTest("canonical Stage 9B-0 run has not been generated")
        summary = json.loads((CANONICAL / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertTrue(all(summary["acceptance"].values()))
        checkpoint = json.loads((CANONICAL / "stage_09b0_checkpoint.json").read_text(encoding="utf-8"))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertEqual(checkpoint["runtime"], self.s.checkpoint["runtime"])


if __name__ == "__main__":
    unittest.main()
