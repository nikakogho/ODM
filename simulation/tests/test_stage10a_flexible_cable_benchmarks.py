from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage10a_flexible_cable_benchmarks as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "stage_10a_flexible_cable_benchmarks.json"
CANONICAL = ROOT / "results" / "stage_10a" / "candidate_distributed_flexible_cable_benchmarks"


class Stage10AFlexibleCableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.audit, cls.acceptance = model.analyze(cls.s)

    def test_boundary_is_independent_simulation_only(self) -> None:
        raw = json.loads(SCENARIO.read_text(encoding="utf-8"))
        self.assertFalse(raw["hardware_predictive"])
        self.assertFalse(raw["motion_authorized"])
        self.assertFalse(raw["support_release_authorized"])
        self.assertFalse(self.audit["boundary"]["integrated_with_stage09b3"])

    def test_parent_checkpoint_is_fresh_passed_and_untouched(self) -> None:
        self.assertEqual(self.s.stage09b3_checkpoint["status"], "STAGE_09B3_CHANGED_GEOMETRY_SUPPORTED_MOTION_PASSED")
        self.assertTrue(all(self.s.stage09b3_checkpoint["acceptance"].values()))
        self.assertEqual(self.s.stage09b3_checkpoint["integrity_sha256"], model._integrity(self.s.stage09b3_checkpoint))

    def test_candidate_cable_properties_are_explicit_and_match_component(self) -> None:
        self.assertEqual(self.s.ea_n, 2_500_000.0)
        self.assertEqual(self.s.linear_density_kg_per_m, 0.015)
        self.assertEqual(self.s.rest_length_m, 25.0)
        self.assertFalse(self.s.component["hardware_predictive"])

    def test_lumped_node_masses_preserve_total_mass(self) -> None:
        masses = model.lumped_node_masses(0.3, (1.0, 2.0, 3.0))
        self.assertEqual(len(masses), 4)
        self.assertAlmostEqual(sum(masses), 1.8, places=14)
        self.assertAlmostEqual(masses[0], 0.15, places=14)
        self.assertAlmostEqual(masses[-1], 0.45, places=14)

    def test_one_segment_reduces_exactly_to_ea_over_length(self) -> None:
        result = model.distributed_axial_forces(((0, 0, 0), (2.02, 0, 0)), ((0, 0, 0), (0, 0, 0)), (2.0,), 1000.0, 0.0)
        self.assertAlmostEqual(result["segment_tensions_n"][0], 10.0, places=11)
        self.assertAlmostEqual(result["strain_energy_j"], 0.1, places=12)

    def test_axial_segments_never_carry_compression(self) -> None:
        result = model.distributed_axial_forces(((0, 0, 0), (0.8, 0, 0)), ((0, 0, 0), (0, 0, 0)), (1.0,), 1000.0, 0.0)
        self.assertEqual(result["segment_tensions_n"], (0.0,))
        self.assertEqual(result["strain_energy_j"], 0.0)

    def test_damping_cannot_create_compressive_force(self) -> None:
        result = model.distributed_axial_forces(((0, 0, 0), (1.01, 0, 0)), ((0, 0, 0), (-100, 0, 0)), (1.0,), 1000.0, 100.0)
        self.assertEqual(result["segment_tensions_n"], (0.0,))

    def test_internal_segment_forces_and_moments_close(self) -> None:
        row = self.audit["kernel_3d"]
        self.assertLess(row["internal_force_residual_n"], 1e-9)
        self.assertLess(row["internal_moment_residual_n_m"], 1e-9)

    def test_kernel_is_rotation_and_translation_invariant(self) -> None:
        row = self.audit["kernel_3d"]
        self.assertLess(row["rotation_covariance_error_n"], 1e-8)
        self.assertLess(row["translation_invariance_error_n"], 1e-8)

    def test_wave_speed_has_correct_ea_and_density_scaling(self) -> None:
        base = model.axial_mode_frequency(10, 1000, 2, 128)
        ea4 = model.axial_mode_frequency(10, 4000, 2, 128)
        density4 = model.axial_mode_frequency(10, 1000, 8, 128)
        self.assertAlmostEqual(ea4["wave_speed_m_per_s"] / base["wave_speed_m_per_s"], 2.0)
        self.assertAlmostEqual(density4["wave_speed_m_per_s"] / base["wave_speed_m_per_s"], 0.5)

    def test_axial_frequency_refines_monotonically(self) -> None:
        rows = self.audit["axial_wave"]["mesh_refinement"]
        self.assertTrue(all(b["relative_error"] < a["relative_error"] for a, b in zip(rows, rows[1:])))
        self.assertLess(rows[-1]["relative_error"], 3e-5)

    def test_axial_time_history_matches_discrete_mode(self) -> None:
        row = self.audit["axial_wave"]["time_integration"]
        self.assertGreater(len(row["samples"]), 400)
        self.assertLess(row["measured_period_relative_error"], 1e-6)

    def test_axial_time_history_conserves_energy(self) -> None:
        row = self.audit["axial_wave"]["time_integration"]
        self.assertLess(row["maximum_energy_relative_drift"], 5e-6)

    def test_axial_half_timestep_converges(self) -> None:
        self.assertLess(self.audit["axial_wave"]["timestep_period_difference_s"], 2e-9)
        self.assertLess(self.audit["axial_wave"]["half_timestep_integration"]["maximum_energy_relative_drift"], self.audit["axial_wave"]["time_integration"]["maximum_energy_relative_drift"])

    def test_catenary_analytic_length_closes(self) -> None:
        cfg = self.s.raw["catenary"]
        a = self.audit["catenary"]["analytic"]["parameter_a_m"]
        reconstructed = 2.0 * a * math.sinh(float(cfg["horizontal_span_m"]) / (2.0 * a))
        self.assertAlmostEqual(reconstructed, float(cfg["rest_length_m"]), places=12)

    def test_catenary_mesh_refines_toward_closed_form(self) -> None:
        rows = self.audit["catenary"]["mesh_refinement"]
        self.assertTrue(all(b["sag_relative_error"] <= a["sag_relative_error"] for a, b in zip(rows, rows[1:])))
        self.assertLess(rows[-1]["sag_relative_error"], 3e-4)

    def test_catenary_force_and_endpoint_residuals_close(self) -> None:
        rows = self.audit["catenary"]["mesh_refinement"]
        self.assertLess(max(row["maximum_node_force_residual_n"] for row in rows), 1e-12)
        self.assertLess(max(row["endpoint_height_error_m"] for row in rows), 1e-12)

    def test_catenary_more_length_means_more_sag_and_less_horizontal_tension(self) -> None:
        rows = self.audit["catenary"]["length_sweep"]
        self.assertTrue(all(b["sag_m"] > a["sag_m"] for a, b in zip(rows, rows[1:])))
        self.assertTrue(all(b["horizontal_tension_n"] < a["horizontal_tension_n"] for a, b in zip(rows, rows[1:])))

    def test_pendulum_reduces_to_small_angle_period(self) -> None:
        row = self.audit["pendulum"]
        self.assertLess(row["period_relative_error"], 0.001)
        self.assertGreater(row["maximum_extension_m"], 0.0)

    def test_pendulum_energy_and_timestep_refinement_close(self) -> None:
        row = self.audit["pendulum"]
        self.assertLess(row["maximum_energy_relative_drift"], 1e-11)
        self.assertLess(row["timestep_period_difference_s"], 1e-10)

    def test_bending_and_tension_operator_refines(self) -> None:
        rows = self.audit["bending"]["mesh_refinement"]
        self.assertTrue(all(b["relative_error"] < a["relative_error"] for a, b in zip(rows, rows[1:])))
        self.assertLess(rows[-1]["relative_error"], 3e-5)

    def test_pure_bending_reduction_is_independently_exercised(self) -> None:
        rows = self.audit["bending"]["pure_bending_mesh_refinement"]
        self.assertTrue(all(row["bending_contribution_fraction"] == 1.0 for row in rows))
        self.assertLess(rows[-1]["relative_error"], 6e-5)

    def test_operating_tension_exposes_negligible_provisional_bending_contribution(self) -> None:
        fraction = self.audit["bending"]["mesh_refinement"][-1]["bending_contribution_fraction"]
        self.assertGreater(fraction, 0.0)
        self.assertLess(fraction, 1e-5)

    def test_all_declared_acceptance_checks_pass(self) -> None:
        self.assertEqual(len(self.acceptance), 18)
        self.assertTrue(all(self.acceptance.values()), [name for name, value in self.acceptance.items() if not value])

    def test_failed_gate_cannot_seal_checkpoint(self) -> None:
        failed = dict(self.acceptance)
        failed[next(iter(failed))] = False
        self.assertIsNone(model.seal_checkpoint(self.s, self.audit, failed))

    def test_checkpoint_integrity_detects_tampering(self) -> None:
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        self.assertIsNotNone(checkpoint)
        assert checkpoint is not None
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        checkpoint["benchmark_summary"]["catenary_sag_m"] += 0.1
        self.assertNotEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))

    def test_parameter_changes_require_no_source_edits(self) -> None:
        raw = json.loads(SCENARIO.read_text(encoding="utf-8"))
        raw["cable"]["axial_rigidity_ea_n"] = 1_250_000.0
        raw["dependencies"]["cable_component"] = str(self.s.cable_component_path)
        component = deepcopy(self.s.component)
        component["axial_rigidity_ea"]["value"] = 1_250_000.0
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            component_path = temp_path / "component.json"
            component_path.write_text(json.dumps(component), encoding="utf-8")
            raw["dependencies"]["cable_component"] = str(component_path)
            scenario_path = temp_path / "scenario.json"
            scenario_path.write_text(json.dumps(raw), encoding="utf-8")
            changed = model.load_scenario(scenario_path)
            self.assertEqual(changed.ea_n, 1_250_000.0)

    def test_invalid_inputs_are_rejected(self) -> None:
        invalid_calls = [
            lambda: model.lumped_node_masses(-1.0, (1.0,)),
            lambda: model.distributed_axial_forces(((0, 0, 0),), ((0, 0, 0),), (), 1.0, 0.0),
            lambda: model.distributed_axial_forces(((0, 0, 0), (0, 0, 0)), ((0, 0, 0),) * 2, (1.0,), 1.0, 0.0),
            lambda: model.axial_mode_frequency(1.0, 1.0, 1.0, 1),
            lambda: model.solve_catenary_parameter(2.0, 1.0),
            lambda: model.bending_tension_mode_frequency(1.0, 1.0, 0.0, 0.0, 8),
        ]
        for call in invalid_calls:
            with self.subTest(call=call):
                with self.assertRaises(model.Stage10AError):
                    call()

    def test_canonical_artifacts_match_current_sources(self) -> None:
        summary = json.loads((CANONICAL / "summary.json").read_text(encoding="utf-8"))
        checkpoint = json.loads((CANONICAL / "stage_10a_checkpoint.json").read_text(encoding="utf-8"))
        sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(summary["scenario_sha256"], sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], sha(Path(model.__file__).resolve()))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertTrue(all(summary["acceptance"].values()))


if __name__ == "__main__":
    unittest.main()
