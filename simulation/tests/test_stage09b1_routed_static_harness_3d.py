from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage09b1_routed_static_harness_3d as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "stage_09b1_routed_static_harness_3d.json"
CANONICAL = ROOT / "results" / "stage_09b1" / "candidate_bilateral_pelvic_yoke_3d"


class Stage09B1RoutedStaticHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.audit, cls.acceptance = model.analyze(cls.s)

    def _portable_source(self) -> dict:
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        source["dependencies"] = {
            "stage_09a_scenario": str(self.s.stage09a_scenario_path),
            "stage_09a_model": str(self.s.stage09a_model_path),
            "stage_09a_checkpoint": str(self.s.stage09a_checkpoint_path),
            "stage_09b0_scenario": str(self.s.stage09b0_scenario_path),
            "stage_09b0_model": str(self.s.stage09b0_model_path),
            "stage_09b0_checkpoint": str(self.s.stage09b0_checkpoint_path),
        }
        return source

    def test_dependency_boundaries_are_fresh_exact_and_static(self) -> None:
        self.assertEqual(self.audit["stage09a_checkpoint_import_error"], 0.0)
        self.assertEqual(self.audit["stage09a_stage09b0_runtime_mismatch"], 0.0)
        self.assertFalse(self.audit["runtime_state_changed"])
        self.assertFalse(self.audit["parent_stage09a_audit_state_advanced"])
        self.assertEqual(self.audit["absolute_time_before_s"], self.audit["absolute_time_after_s"])
        self.assertFalse(self.s.stage09a_checkpoint["motion_authorized"])
        self.assertFalse(self.s.stage09b0_checkpoint["support_release_authorized"])

    def test_all_numeric_design_measurements_have_declared_provenance(self) -> None:
        self.assertGreater(self.s.measurement_count, 0)
        self.assertEqual(sum(self.s.measurement_source_counts.values()), self.s.measurement_count)
        self.assertTrue(set(self.s.measurement_source_counts) <= set(self.s.sources))
        self.assertGreater(self.s.measurement_source_counts["provisional_bilateral_yoke_v1"], 0)

    def test_minimum_energy_solver_matches_hand_solvable_identity_wrench(self) -> None:
        columns = tuple(
            tuple(1.0 if row == column else 0.0 for row in range(6))
            for column in range(6)
        )
        target = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
        result = model.minimum_energy_nonnegative_wrench_solution(columns, (1.0,) * 6, target)
        for actual, expected in zip(result["tensions_n"], target, strict=True):
            self.assertAlmostEqual(actual, expected, places=12)
        self.assertLess(result["residual_6d_norm"], 1e-12)

    def test_minimum_energy_solver_rejects_required_compression(self) -> None:
        columns = tuple(
            tuple(1.0 if row == column else 0.0 for row in range(6))
            for column in range(6)
        )
        with self.assertRaisesRegex(model.Stage09B1Error, "no nonnegative"):
            model.minimum_energy_nonnegative_wrench_solution(
                columns, (1.0,) * 6, (-1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
            )

    def test_inherited_virtual_connectors_are_inside_but_new_frame_clears_body(self) -> None:
        geometry = self.audit["geometry"]
        self.assertLess(geometry["minimum_inherited_connector_body_clearance_m"], 0.0)
        self.assertGreaterEqual(
            geometry["minimum_cable_eye_body_clearance_m"],
            self.s.gates["minimum_cable_eye_body_clearance_m"],
        )
        self.assertGreaterEqual(
            geometry["minimum_frame_member_body_clearance_m"],
            self.s.gates["minimum_frame_member_body_clearance_m"],
        )
        self.assertGreater(geometry["minimum_connector_relocation_m"], 0.20)

    def test_all_eight_branches_are_tension_only_and_close_the_6d_wrench(self) -> None:
        frame = self.audit["frame_equilibrium"]
        tensions = [row["tension_n"] for row in frame["branches"].values()]
        self.assertEqual(len(tensions), 8)
        self.assertGreaterEqual(min(tensions), self.s.gates["minimum_branch_tension_n"])
        self.assertTrue(all(frame["solver"]["active_branches"]))
        self.assertLess(frame["force_residual_n"], self.s.gates["maximum_frame_force_residual_n"])
        self.assertLess(frame["moment_residual_n_m"], self.s.gates["maximum_frame_moment_residual_n_m"])

    def test_reference_lengths_reconstruct_each_solved_tension_without_compression(self) -> None:
        for row in self.audit["frame_equilibrium"]["branches"].values():
            reconstructed = self.s.axial_rigidity_n * (
                row["straight_span_m"] - row["sized_reference_length_m"]
            ) / row["sized_reference_length_m"]
            self.assertAlmostEqual(reconstructed, row["tension_n"], places=8)
            self.assertGreater(row["sized_reference_length_m"], 0.0)
            self.assertGreater(row["required_take_up_m"], 0.0)
            self.assertLess(row["required_take_up_m"], self.s.adjuster_travel_m)

    def test_every_route_has_exact_force_and_moment_action_reaction_ledgers(self) -> None:
        finest = self.audit["route_network"]["meshes"][str(self.s.mesh_counts[-1])]
        self.assertEqual(set(finest), {branch.name for branch in self.s.branches})
        for row in finest.values():
            self.assertLess(row["route_force_closure_n"], self.s.gates["maximum_body_force_closure_n"])
            self.assertLess(row["route_moment_closure_n_m"], self.s.gates["maximum_body_moment_closure_n_m"])
            self.assertGreater(row["route_length_m"], 0.0)
            self.assertGreater(row["minimum_segment_length_m"], 0.0)
            self.assertGreaterEqual(row["maximum_declared_polyline_chord_penetration_m"], 0.0)
            self.assertLessEqual(
                row["maximum_declared_polyline_chord_penetration_m"],
                self.s.gates["maximum_declared_route_chord_penetration_m"],
            )

    def test_network_body_ledger_closes_against_cable_load(self) -> None:
        route = self.audit["route_network"]
        self.assertLess(route["body_force_closure_n"], self.s.gates["maximum_body_force_closure_n"])
        self.assertLess(route["body_moment_closure_n_m"], self.s.gates["maximum_body_moment_closure_n_m"])

    def test_declared_contact_is_projected_and_no_undeclared_proxy_is_tunneled(self) -> None:
        route = self.audit["route_network"]
        self.assertGreater(route["maximum_raw_declared_contact_penetration_m"], 0.0)
        self.assertGreater(route["maximum_contact_projection_m"], 0.0)
        self.assertLessEqual(
            route["maximum_corrected_contact_penetration_m"],
            self.s.gates["maximum_corrected_contact_penetration_m"],
        )
        self.assertLessEqual(
            route["maximum_unmodeled_penetration_m"],
            self.s.gates["maximum_unmodeled_route_penetration_m"],
        )

    def test_route_mesh_refinement_is_monotone_enough_and_below_gate(self) -> None:
        route = self.audit["route_network"]
        self.assertEqual(route["finest_mesh_count"], 256)
        self.assertLess(
            route["maximum_last_refinement_route_length_difference_m"],
            self.s.gates["maximum_route_mesh_length_difference_m"],
        )
        meshes = route["meshes"]
        refinement_maxima = []
        for left, right in zip(self.s.mesh_counts, self.s.mesh_counts[1:]):
            refinement_maxima.append(max(
                abs(meshes[str(right)][name]["route_length_m"] - meshes[str(left)][name]["route_length_m"])
                for name in meshes[str(right)]
            ))
        for name in meshes[str(self.s.mesh_counts[-1])]:
            lengths = [meshes[str(count)][name]["route_length_m"] for count in self.s.mesh_counts]
            self.assertTrue(all(right >= left for left, right in zip(lengths, lengths[1:])))
        self.assertLess(refinement_maxima[-1], refinement_maxima[0])

    def test_friction_capacity_matches_capstan_law_and_every_group_sticks(self) -> None:
        friction = self.audit["friction"]
        self.assertTrue(friction["all_stick"])
        self.assertGreaterEqual(
            friction["minimum_capacity_margin_ratio"],
            self.s.gates["minimum_friction_capacity_ratio_margin"],
        )
        for name, row in friction["groups"].items():
            group = name.split("_", 1)[1]
            self.assertAlmostEqual(
                row["capacity_ratio"],
                math.exp(self.s.friction_coefficient * self.s.wrap_angles_rad[group]),
                places=12,
            )

    def test_mirror_and_arbitrary_rigid_transform_invariance(self) -> None:
        self.assertLess(
            self.audit["left_right_tension_mirror_error_n"],
            self.s.gates["maximum_left_right_tension_mirror_error_n"],
        )
        rigid = self.audit["rigid_transform"]
        self.assertLess(rigid["force_covariance_error_n"], self.s.gates["maximum_rigid_transform_force_error_n"])
        self.assertLess(rigid["moment_covariance_error_n_m"], self.s.gates["maximum_rigid_transform_moment_error_n_m"])

    def test_parameter_changes_recompute_geometry_tension_and_friction(self) -> None:
        state, _ = model.s09a._load_checkpoint_runtime(self.s.stage09a)
        _, scene, _ = model.s09a.analyze(self.s.stage09a)
        lines = model.i22c._line_states(self.s.stage09a.i22c, state)
        baseline_geometry = model._frame_geometry(self.s, scene)
        wider_geometry = model._frame_geometry(self.s, scene, halfspan_m=self.s.halfspan_m + 0.01)
        baseline = model._solve_frame(self.s, scene, baseline_geometry, lines)
        wider = model._solve_frame(self.s, scene, wider_geometry, lines)
        self.assertNotEqual(baseline_geometry["cable_eyes_world_m"], wider_geometry["cable_eyes_world_m"])
        self.assertGreater(
            max(abs(baseline["branches"][name]["tension_n"] - wider["branches"][name]["tension_n"]) for name in baseline["branches"]),
            1.0,
        )
        changed_offsets = dict(self.s.eye_offsets_local_m)
        base_offset = changed_offsets["waist_front"]
        changed_offsets["waist_front"] = (base_offset[0] + 0.01, base_offset[1], base_offset[2])
        changed_scenario = replace(self.s, eye_offsets_local_m=changed_offsets)
        changed_geometry = model._frame_geometry(changed_scenario, scene)
        self.assertNotEqual(
            baseline_geometry["strap_eyes_world_m"]["left_waist_front"],
            changed_geometry["strap_eyes_world_m"]["left_waist_front"],
        )
        low_mu = model._friction_audit(self.s, baseline, friction_coefficient=0.25)
        high_mu = model._friction_audit(self.s, baseline, friction_coefficient=0.35)
        self.assertLess(low_mu["minimum_capacity_margin_ratio"], high_mu["minimum_capacity_margin_ratio"])

    def test_full_27_case_fit_geometry_and_friction_sweep_passes(self) -> None:
        stress = self.audit["stress_sweep"]
        self.assertEqual(stress["case_count"], 27)
        self.assertEqual(stress["feasible_case_count"], 27)
        self.assertTrue(stress["all_feasible"])
        self.assertGreaterEqual(stress["minimum_tension_n"], self.s.gates["minimum_branch_tension_n"])
        self.assertGreaterEqual(
            stress["minimum_friction_capacity_margin_ratio"],
            self.s.gates["minimum_friction_capacity_ratio_margin"],
        )

    def test_nine_case_independent_cable_load_imbalance_sweep_passes(self) -> None:
        stress = self.audit["load_imbalance_sweep"]
        self.assertEqual(stress["case_count"], 9)
        self.assertEqual(stress["feasible_case_count"], 9)
        self.assertTrue(stress["all_feasible"])
        self.assertGreaterEqual(stress["minimum_branch_tension_n"], self.s.gates["minimum_branch_tension_n"])
        self.assertGreaterEqual(
            stress["minimum_friction_capacity_margin_ratio"],
            self.s.gates["minimum_friction_capacity_ratio_margin"],
        )
        worst_asymmetry = max(
            abs(row["left_cable_load_multiplier"] - row["right_cable_load_multiplier"])
            for row in stress["rows"]
        )
        self.assertAlmostEqual(worst_asymmetry, 0.4, places=12)

    def test_pressure_is_descriptive_and_never_used_as_human_acceptance(self) -> None:
        self.assertIn("descriptive", self.audit["pressure_semantics"])
        self.assertIn("no_injury", self.audit["pressure_semantics"])
        self.assertFalse(any("pressure" in name for name in self.s.gates))
        finest = self.audit["route_network"]["meshes"][str(self.s.mesh_counts[-1])]
        self.assertTrue(all(row["descriptive_pressure_pa"] > 0.0 for row in finest.values()))

    def test_relocated_connectors_explicitly_invalidate_prior_motion(self) -> None:
        self.assertTrue(self.audit["connector_geometry_changed"])
        self.assertTrue(self.audit["upstream_motion_revalidation_required"])
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        assert checkpoint is not None
        self.assertFalse(checkpoint["motion_authorized"])
        self.assertFalse(checkpoint["support_release_authorized"])
        self.assertTrue(checkpoint["upstream_motion_revalidation_required"])

    def test_invalid_provenance_mesh_topology_sweep_and_semantics_are_rejected(self) -> None:
        source = self._portable_source()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.json"
            cases = []
            changed = deepcopy(source)
            changed["topology"]["frame_tube_radius"]["source"] = "unknown"
            cases.append((changed, "unknown source"))
            changed = deepcopy(source)
            changed["contact_and_friction"]["route_mesh_counts"] = [32, 16, 64]
            cases.append((changed, "strictly increasing"))
            changed = deepcopy(source)
            changed["topology"]["branches"].pop("left_leg_back")
            cases.append((changed, "requires eight"))
            changed = deepcopy(source)
            changed["design_sweeps"]["friction_coefficients"]["value"][0] = -0.1
            cases.append((changed, "positive geometry/material"))
            changed = deepcopy(source)
            changed["contact_and_friction"]["pressure_output_semantics"] = "safe pressure"
            cases.append((changed, "prohibit an injury criterion"))
            for document, message in cases:
                path.write_text(json.dumps(document), encoding="utf-8")
                with self.assertRaisesRegex(model.Stage09B1Error, message):
                    model.load_scenario(path)

    def test_failed_gate_cannot_seal_and_passed_checkpoint_is_integrity_hashed(self) -> None:
        failed = dict(self.acceptance)
        failed[next(iter(failed))] = False
        self.assertIsNone(model.seal_checkpoint(self.s, self.audit, failed))
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        self.assertIsNotNone(checkpoint)
        assert checkpoint is not None
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertEqual(checkpoint["runtime"], self.s.stage09b0_checkpoint["runtime"])

    def test_all_acceptance_and_canonical_artifacts_are_current(self) -> None:
        self.assertTrue(all(self.acceptance.values()))
        summary = json.loads((CANONICAL / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertTrue(all(summary["acceptance"].values()))
        self.assertFalse(summary["motion_authorized"])
        checkpoint = json.loads((CANONICAL / "stage_09b1_checkpoint.json").read_text(encoding="utf-8"))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertEqual(checkpoint["runtime"], self.s.stage09b0_checkpoint["runtime"])
        visual = json.loads((CANONICAL / "visualization_data.json").read_text(encoding="utf-8"))
        self.assertEqual(len(visual["routes"]), 8)
        self.assertEqual(visual["stress_sweep"]["case_count"], 27)
        self.assertEqual(visual["load_imbalance_sweep"]["case_count"], 9)


if __name__ == "__main__":
    unittest.main()
