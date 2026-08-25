from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import tempfile
import unittest

from simulation.src.odm_sim import stage09b2_static_yoke_hardware_3d as model


ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "simulation" / "scenarios" / "stage_09b2_static_yoke_hardware_3d.json"
CANONICAL = ROOT / "simulation" / "results" / "stage_09b2" / "candidate_demountable_s355_yoke_static_hardware_3d"


class Stage09B2StaticYokeHardwareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.s = model.load_scenario(SCENARIO)
        cls.audit, cls.acceptance = model.analyze(cls.s)

    def _portable_source(self) -> dict:
        source = json.loads(SCENARIO.read_text(encoding="utf-8"))
        dependencies = source["dependencies"]
        dependencies["stage_09b1_scenario"] = str(self.s.parent_scenario_path)
        dependencies["stage_09b1_model"] = str(self.s.parent_model_path)
        dependencies["stage_09b1_checkpoint"] = str(self.s.parent_checkpoint_path)
        return source

    def test_parent_checkpoint_is_fresh_and_runtime_is_not_advanced(self) -> None:
        self.assertTrue(self.audit["parent_acceptance_all_true"])
        self.assertLessEqual(self.audit["parent_checkpoint_import_error"], self.s.gates["maximum_checkpoint_import_error"])
        self.assertFalse(self.audit["parent_runtime_state_changed"])
        self.assertFalse(self.audit["parent_state_advanced"])
        self.assertEqual(self.audit["absolute_time_before_s"], self.audit["absolute_time_after_s"])

    def test_every_numeric_input_has_declared_provenance(self) -> None:
        self.assertGreater(self.s.measurement_count, 0)
        self.assertEqual(sum(self.s.measurement_source_counts.values()), self.s.measurement_count)
        self.assertGreater(self.s.measurement_source_counts["arcelormittal_en10219_range"], 0)
        self.assertGreater(self.s.measurement_source_counts["ssab_s355j2h_properties"], 0)
        self.assertGreater(self.s.measurement_source_counts["bossard_iso898_fastener_properties"], 0)

    def test_square_hollow_section_matches_closed_form(self) -> None:
        row = model.square_hollow_section(0.025, 0.002, 210e9, 0.3, 7850.0)
        inner = 0.021
        self.assertAlmostEqual(row["area_m2"], 0.025 ** 2 - inner ** 2, places=15)
        self.assertAlmostEqual(row["iy_m4"], (0.025 ** 4 - inner ** 4) / 12.0, places=15)
        self.assertAlmostEqual(row["mass_per_length_kg_m"], row["area_m2"] * 7850.0, places=12)
        self.assertAlmostEqual(row["shear_pa"], 210e9 / 2.6, places=3)

    def test_axial_bar_reduces_to_fl_over_ea(self) -> None:
        section = model.square_hollow_section(0.025, 0.002, 210e9, 0.3, 7850.0)
        nodes = {"a": (0.0, 0.0, 0.0), "b": (1.0, 0.0, 0.0)}
        members = (model.Member("bar", "a", "b", "welded"),)
        loads = {"b": (1000.0, 0.0, 0.0, 0.0, 0.0, 0.0)}
        constraints = tuple(("a", dof) for dof in range(6))
        solved = model.beam_solve(nodes, members, loads, section, constrained_dofs=constraints)
        expected = 1000.0 / (section["young_pa"] * section["area_m2"])
        self.assertAlmostEqual(solved["displacements"][6], expected, delta=expected * 1e-9)
        self.assertAlmostEqual(solved["members"]["bar"]["ends"][0]["axial_force_n"], 1000.0, places=7)

    def test_cantilever_reduces_to_euler_bernoulli_tip_solution(self) -> None:
        section = model.square_hollow_section(0.025, 0.002, 210e9, 0.3, 7850.0)
        nodes = {"a": (0.0, 0.0, 0.0), "b": (1.0, 0.0, 0.0)}
        members = (model.Member("beam", "a", "b", "welded"),)
        loads = {"b": (0.0, 100.0, 0.0, 0.0, 0.0, 0.0)}
        constraints = tuple(("a", dof) for dof in range(6))
        solved = model.beam_solve(nodes, members, loads, section, constrained_dofs=constraints)
        expected = 100.0 / (3.0 * section["young_pa"] * section["iz_m4"])
        self.assertAlmostEqual(abs(solved["displacements"][7]), expected, delta=expected * 1e-9)

    def test_rotating_a_square_section_bar_preserves_response(self) -> None:
        section = model.square_hollow_section(0.025, 0.002, 210e9, 0.3, 7850.0)
        constraints = tuple(("a", dof) for dof in range(6))
        first = model.beam_solve(
            {"a": (0.0, 0.0, 0.0), "b": (1.0, 0.0, 0.0)},
            (model.Member("beam", "a", "b", "welded"),),
            {"b": (0.0, 100.0, 0.0, 0.0, 0.0, 0.0)}, section,
            constrained_dofs=constraints,
        )
        second = model.beam_solve(
            {"a": (0.0, 0.0, 0.0), "b": (0.0, 0.0, 1.0)},
            (model.Member("beam", "a", "b", "welded"),),
            {"b": (0.0, 100.0, 0.0, 0.0, 0.0, 0.0)}, section,
            constrained_dofs=constraints,
        )
        self.assertAlmostEqual(first["maximum_displacement_m"], second["maximum_displacement_m"], places=12)
        self.assertAlmostEqual(first["maximum_von_mises_pa"], second["maximum_von_mises_pa"], places=5)

    def test_singular_mechanism_is_rejected(self) -> None:
        section = model.square_hollow_section(0.025, 0.002, 210e9, 0.3, 7850.0)
        with self.assertRaisesRegex(model.Stage09B2Error, "singular"):
            model.beam_solve(
                {"a": (0.0, 0.0, 0.0), "b": (1.0, 0.0, 0.0), "c": (2.0, 0.0, 0.0)},
                (model.Member("bar", "a", "b", "welded"),),
                {"b": (0.0, 1.0, 0.0, 0.0, 0.0, 0.0)}, section,
                constrained_dofs=tuple(("a", dof) for dof in range(6)),
            )

    def test_candidate_has_two_side_frames_and_two_removable_crossbars(self) -> None:
        members = self.audit["geometry"]["members"]
        self.assertEqual(len(members), 22)
        self.assertEqual(sum(row["connection"] == "bolted_flange" for row in members), 2)
        self.assertEqual(sum(row["connection"] == "welded" for row in members), 20)
        self.assertEqual({row["name"] for row in members if row["connection"] == "bolted_flange"}, {"front_crossbar", "rear_crossbar"})

    def test_free_body_loads_and_artificial_supports_close(self) -> None:
        self.assertLessEqual(self.audit["maximum_external_force_residual_n"], self.s.gates["maximum_nodal_force_residual_n"])
        self.assertLessEqual(self.audit["maximum_external_moment_residual_n_m"], self.s.gates["maximum_nodal_moment_residual_n_m"])
        self.assertLessEqual(self.audit["maximum_artificial_support_reaction_n"], self.s.gates["maximum_artificial_support_reaction_n"])
        self.assertLessEqual(self.audit["maximum_artificial_support_reaction_n_m"], self.s.gates["maximum_artificial_support_reaction_n_m"])

    def test_full_27_case_static_load_campaign_passes(self) -> None:
        load = self.audit["load_campaign"]
        self.assertEqual(load["case_count"], 27)
        self.assertLessEqual(load["maximum_member_yield_utilization"], self.s.gates["maximum_member_yield_utilization"])
        self.assertLessEqual(load["maximum_member_buckling_utilization"], self.s.gates["maximum_member_buckling_utilization"])
        self.assertLessEqual(load["maximum_weld_utilization"], self.s.gates["maximum_weld_utilization"])
        self.assertLessEqual(load["maximum_flange_utilization"], self.s.gates["maximum_flange_bolt_utilization"])
        self.assertAlmostEqual(load["worst_case"]["static_development_multiplier"], 2.5, places=12)
        self.assertAlmostEqual(load["worst_case"]["left_cable_multiplier"], 1.2, places=12)
        self.assertAlmostEqual(load["worst_case"]["right_cable_multiplier"], 1.2, places=12)

    def test_linear_load_scaling_is_exact(self) -> None:
        rows = self.audit["load_campaign"]["rows"]
        base = next(row for row in rows if row["left_cable_multiplier"] == 1.0 and row["right_cable_multiplier"] == 1.0 and row["static_development_multiplier"] == 1.0)
        doubled = next(row for row in rows if row["left_cable_multiplier"] == 1.0 and row["right_cable_multiplier"] == 1.0 and row["static_development_multiplier"] == 2.0)
        self.assertAlmostEqual(doubled["maximum_member_yield_utilization"], 2.0 * base["maximum_member_yield_utilization"], places=10)
        self.assertAlmostEqual(doubled["maximum_displacement_m"], 2.0 * base["maximum_displacement_m"], places=12)

    def test_nominal_left_right_member_symmetry(self) -> None:
        members = self.audit["nominal"]["member_screen"]["members"]
        for name, row in members.items():
            if not name.startswith("left_"):
                continue
            mirror = "right_" + name[len("left_"):]
            self.assertIn(mirror, members)
            self.assertAlmostEqual(row["maximum_von_mises_pa"], members[mirror]["maximum_von_mises_pa"], delta=0.1)

    def test_member_buckling_and_fatigue_screens_are_explicit(self) -> None:
        load = self.audit["load_campaign"]
        self.assertLessEqual(load["nominal_member_fatigue_utilization"], self.s.gates["maximum_nominal_fatigue_utilization"])
        self.assertLessEqual(load["nominal_weld_group_fatigue_utilization"], self.s.gates["maximum_nominal_fatigue_utilization"])
        self.assertIn("not validated", self.audit["fatigue_semantics"])
        self.assertTrue(all(row["euler_pinned_load_n"] > 0.0 for row in self.audit["nominal"]["member_screen"]["members"].values()))

    def test_weld_and_crossbar_flange_reactions_are_screened(self) -> None:
        nominal = self.audit["nominal"]
        self.assertEqual(nominal["weld_screen"]["connection_count"], 40)
        self.assertEqual(nominal["flange_screen"]["connection_count"], 4)
        self.assertLess(nominal["weld_screen"]["maximum_utilization"], 1.0)
        self.assertLess(nominal["flange_screen"]["maximum_utilization"], 1.0)

    def test_full_27_case_manufacturing_tolerance_campaign_passes(self) -> None:
        campaign = self.audit["manufacturing_campaign"]
        self.assertEqual(campaign["case_count"], 27)
        self.assertLessEqual(campaign["maximum_member_yield_utilization"], self.s.gates["maximum_member_yield_utilization"])
        self.assertLessEqual(campaign["maximum_member_buckling_utilization"], self.s.gates["maximum_member_buckling_utilization"])
        self.assertLessEqual(campaign["maximum_weld_utilization"], self.s.gates["maximum_weld_utilization"])
        self.assertLessEqual(campaign["maximum_flange_utilization"], self.s.gates["maximum_flange_bolt_utilization"])

    def test_cable_and_webbing_pin_lug_interfaces_pass_worst_tolerances(self) -> None:
        campaign = self.audit["manufacturing_campaign"]
        self.assertLessEqual(campaign["maximum_cable_interface_utilization"], self.s.gates["maximum_lug_pin_utilization"])
        self.assertLessEqual(campaign["maximum_webbing_interface_utilization"], self.s.gates["maximum_lug_pin_utilization"])
        self.assertGreaterEqual(campaign["minimum_cable_termination_capacity_margin"], self.s.gates["minimum_termination_capacity_margin"])
        self.assertGreaterEqual(campaign["minimum_webbing_termination_capacity_margin"], self.s.gates["minimum_termination_capacity_margin"])

    def test_pin_hole_and_webbing_cable_gaps_are_assemblable(self) -> None:
        assembly = self.audit["assembly"]
        for limits in (assembly["cable_pin_hole_clearance_range_m"], assembly["webbing_bar_hole_clearance_range_m"]):
            self.assertGreaterEqual(limits[0], self.s.gates["minimum_pin_hole_diametral_clearance_m"])
            self.assertLessEqual(limits[1], self.s.gates["maximum_pin_hole_diametral_clearance_m"])
        self.assertGreaterEqual(assembly["cable_each_side_assembly_clearance_m"], self.s.cable_eye["side_clearance_m"])
        self.assertGreaterEqual(assembly["webbing_each_side_assembly_clearance_m"], self.s.webbing_eye["side_clearance_m"])
        self.assertGreaterEqual(assembly["flange_tool_radial_clearance_m"], self.s.tool_clearance_m)

    def test_full_27_case_fit_halfspan_and_position_clearance_campaign_passes(self) -> None:
        campaign = self.audit["clearance_campaign"]
        self.assertEqual(campaign["case_count"], 27)
        self.assertGreaterEqual(campaign["minimum_member_body_clearance_m"], self.s.gates["minimum_member_body_clearance_m"])
        self.assertGreaterEqual(campaign["minimum_interface_body_clearance_m"], self.s.gates["minimum_interface_body_clearance_m"])

    def test_deflection_and_mass_are_finite_and_explicit(self) -> None:
        self.assertLessEqual(self.audit["manufacturing_campaign"]["maximum_displacement_m"], self.s.gates["maximum_elastic_displacement_m"])
        self.assertGreater(self.audit["mass"]["estimated_modeled_hardware_mass_kg"], 0.0)
        self.assertTrue(math.isfinite(self.audit["mass"]["estimated_modeled_hardware_mass_kg"]))
        self.assertGreater(self.audit["mass"]["tube_length_m"], 4.0)

    def test_invalid_sources_geometry_topology_and_semantics_are_rejected(self) -> None:
        source = self._portable_source()
        cases = []
        changed = deepcopy(source)
        changed["tube_section"]["outside_width"]["source"] = "unknown"
        cases.append((changed, "unknown source"))
        changed = deepcopy(source)
        changed["tube_section"]["wall_thickness"]["value"] = 0.013
        cases.append((changed, "positive hollow interior"))
        changed = deepcopy(source)
        changed["topology"]["frame_members"].pop()
        cases.append((changed, "22 uniquely"))
        changed = deepcopy(source)
        changed["load_cases"]["load_multiplier_semantics"] = "safety factor"
        cases.append((changed, "prohibit a regulatory"))
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.json"
            for document, message in cases:
                path.write_text(json.dumps(document), encoding="utf-8")
                with self.assertRaisesRegex(model.Stage09B2Error, message):
                    model.load_scenario(path)

    def test_failed_gate_cannot_seal_and_passed_checkpoint_is_hashed(self) -> None:
        failed = dict(self.acceptance)
        failed[next(iter(failed))] = False
        self.assertIsNone(model.seal_checkpoint(self.s, self.audit, failed))
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        self.assertIsNotNone(checkpoint)
        assert checkpoint is not None
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        self.assertEqual(checkpoint["runtime"], self.s.parent_checkpoint["runtime"])
        self.assertFalse(checkpoint["motion_authorized"])
        self.assertFalse(checkpoint["support_release_authorized"])

    def test_every_development_gate_passes_without_human_use_claim(self) -> None:
        self.assertTrue(all(self.acceptance.values()))
        checkpoint = model.seal_checkpoint(self.s, self.audit, self.acceptance)
        assert checkpoint is not None
        self.assertFalse(checkpoint["hardware_predictive"])
        self.assertGreaterEqual(len(checkpoint["not_modeled"]), 8)
        self.assertTrue(checkpoint["upstream_motion_revalidation_required"])

    def test_canonical_artifacts_are_current(self) -> None:
        summary = json.loads((CANONICAL / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["scenario_sha256"], model._sha(SCENARIO))
        self.assertEqual(summary["model_sha256"], model._sha(Path(model.__file__).resolve()))
        self.assertTrue(all(summary["acceptance"].values()))
        checkpoint = json.loads((CANONICAL / "stage_09b2_checkpoint.json").read_text(encoding="utf-8"))
        self.assertEqual(checkpoint["integrity_sha256"], model._integrity(checkpoint))
        visual = json.loads((CANONICAL / "visualization_data.json").read_text(encoding="utf-8"))
        self.assertEqual(len(visual["geometry"]["members"]), 22)
        self.assertEqual(visual["load_campaign"]["case_count"], 27)
        self.assertEqual(visual["manufacturing_campaign"]["case_count"], 27)
        self.assertEqual(visual["clearance_campaign"]["case_count"], 27)


if __name__ == "__main__":
    unittest.main()
