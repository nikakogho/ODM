from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage09a_harness_geometry_3d as model


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "stage_09a_harness_geometry_3d.json"
CANONICAL = ROOT / "results" / "stage_09a" / "candidate_parameterized_harness_3d"


class Stage09AHarnessGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.audit, cls.scene, cls.acceptance = model.analyze(cls.s)

    def test_boundary_is_static_nonpredictive_and_supported(self) -> None:
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        self.assertFalse(source["hardware_predictive"])
        self.assertFalse(source["motion_authorized"])
        self.assertFalse(self.s.checkpoint["support_release_authorized"])
        self.assertTrue(self.s.checkpoint["supports"]["wall_contact_active"])
        self.assertFalse(self.s.checkpoint["supports"]["ground_active"])
        self.assertFalse(self.audit["state_advanced"])

    def test_mass_allocation_preserves_parent_and_160kg_totals(self) -> None:
        mass = self.audit["mass"]
        self.assertEqual(mass["person_mass_kg"], 120.0)
        self.assertEqual(mass["carried_system_mass_kg"], 40.0)
        self.assertEqual(mass["region_total_kg"], 160.0)
        self.assertEqual(mass["region_parent_masses_kg"], mass["dynamic_parent_masses_kg"])

    def test_every_measurement_has_resolved_provenance(self) -> None:
        self.assertGreater(self.s.measurement_count, 0)
        self.assertEqual(sum(self.s.measurement_source_counts.values()), self.s.measurement_count)
        self.assertTrue(all(name in self.s.sources for name in self.s.measurement_source_counts))

    def test_default_load_nodes_reproduce_inherited_body_local_coordinates(self) -> None:
        expected = {
            "left_upper_load": (-0.18, -0.15, 0.0), "right_upper_load": (0.18, -0.15, 0.0),
            "left_lower_load": (-0.14, 0.15, 0.0), "right_lower_load": (0.14, 0.15, 0.0),
        }
        for name, values in expected.items():
            actual = self.scene["nodes_body_local_m"][name]
            for observed, wanted in zip(actual, values, strict=True):
                self.assertAlmostEqual(observed, wanted, places=14)

    def test_world_local_transforms_roundtrip_and_declared_pairs_mirror(self) -> None:
        self.assertLess(self.audit["transform_roundtrip_error_m"], 1e-12)
        self.assertEqual(self.audit["mirror_error_m"], 0.0)

    def test_connector_force_and_moment_reduction_is_exact(self) -> None:
        load = self.audit["load_mapping"]
        self.assertEqual(load["maximum_connector_error_m"], 0.0)
        self.assertEqual(load["maximum_force_closure_n"], 0.0)
        self.assertLess(load["maximum_moment_closure_n_m"], 1e-9)
        for side in ("left", "right"):
            self.assertAlmostEqual(load["sides"][side]["upper_force_fraction"], 0.55)

    def test_routes_are_connected_and_cover_required_categories(self) -> None:
        self.assertEqual(self.audit["routes"]["count"], 9)
        self.assertGreater(self.audit["routes"]["minimum_segment_length_m"], 0.01)
        self.assertTrue(set(self.s.required_route_categories) <= set(self.audit["routes"]["categories"]))

    def test_arbitrary_rigid_transform_preserves_geometry_and_wrenches(self) -> None:
        row = self.audit["rigid_transform"]
        self.assertLess(row["maximum_route_length_error_m"], 1e-12)
        self.assertLess(row["maximum_force_covariance_error_n"], 1e-9)
        self.assertLess(row["maximum_moment_covariance_error_n_m"], 1e-9)

    def test_json_only_fit_and_origin_variations_propagate(self) -> None:
        self.assertTrue(self.audit["fit_route_ordering"])
        self.assertGreater(self.audit["dimension_response_minimum_m"], 0.001)
        self.assertGreater(self.audit["shift_response_minimum_m"], 0.001)
        for row in self.audit["sensitivity"].values():
            self.assertTrue(row["requires_dynamics_rerun"])
            self.assertLess(row["maximum_force_closure_n"], 1e-9)
            self.assertLess(row["maximum_moment_closure_n_m"], 1e-9)
            self.assertGreater(max(row["connector_moment_changes_n_m"].values()), 0.0)

    def test_broad_fit_and_placement_sweep_is_finite_and_closes(self) -> None:
        stress = self.audit["stress_sweep"]
        self.assertEqual(stress["case_count"], 81)
        self.assertTrue(stress["all_coordinates_finite"])
        self.assertLess(stress["maximum_transform_roundtrip_error_m"], 1e-12)
        self.assertLess(stress["maximum_force_closure_n"], 1e-9)
        self.assertLess(stress["maximum_moment_closure_n_m"], 1e-9)
        self.assertGreater(stress["minimum_route_segment_length_m"], 0.01)

    def test_unknown_provenance_and_nonunit_frame_are_rejected(self) -> None:
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.json"
            changed = deepcopy(source)
            changed["person_and_load_case"]["standing_height"]["source"] = "unknown"
            changed["dependencies"] = {
                "i2_2c_scenario": str(self.s.i22c_scenario_path),
                "i2_2c_model": str(self.s.i22c_model_path),
                "i2_2c_checkpoint": str(self.s.checkpoint_path),
            }
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaisesRegex(model.Stage09AError, "unknown source"):
                model.load_scenario(path)
            changed = deepcopy(source)
            changed["harness_frames"]["torso_harness"]["orientation_parent_local"]["value"] = [2, 0, 0, 0]
            changed["dependencies"] = {
                "i2_2c_scenario": str(self.s.i22c_scenario_path),
                "i2_2c_model": str(self.s.i22c_model_path),
                "i2_2c_checkpoint": str(self.s.checkpoint_path),
            }
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaisesRegex(model.Stage09AError, "unit length"):
                model.load_scenario(path)

    def test_mutated_parent_checkpoint_is_rejected(self) -> None:
        self.assertEqual(self.s.checkpoint["integrity_sha256"], model.i22c._checkpoint_integrity(self.s.checkpoint))
        changed = deepcopy(self.s.checkpoint)
        changed["runtime"]["battery"]["soc"] -= 0.01
        self.assertNotEqual(changed["integrity_sha256"], model.i22c._checkpoint_integrity(changed))

    def test_failed_gate_cannot_seal_and_passed_gate_can(self) -> None:
        failed = dict(self.acceptance)
        failed[next(iter(failed))] = False
        self.assertIsNone(model.seal_checkpoint(self.s, self.audit, failed))
        sealed = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        self.assertIsNotNone(sealed)
        assert sealed is not None
        self.assertEqual(sealed["integrity_sha256"], model._integrity(sealed))
        self.assertEqual(sealed["runtime"], self.s.checkpoint["runtime"])

    def test_all_acceptance_and_canonical_artifacts_are_current(self) -> None:
        self.assertTrue(all(self.acceptance.values()))
        if not (CANONICAL / "summary.json").exists():
            self.skipTest("canonical Stage 9A run has not been generated")
        summary = json.loads((CANONICAL / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertTrue(all(summary["acceptance"].values()))
        checkpoint = json.loads((CANONICAL / "stage_09a_checkpoint.json").read_text(encoding="utf-8"))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertEqual(checkpoint["runtime"], self.s.checkpoint["runtime"])


if __name__ == "__main__":
    unittest.main()
