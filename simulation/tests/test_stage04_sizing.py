from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage04_sizing import (  # noqa: E402
    Stage04SizingError,
    evaluate_design,
    load_stage04_sizing_scenario,
    spool_capacity_m,
)


class Stage04SizingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage04_sizing_scenario(
            SIMULATION_ROOT / "scenarios" / "stage_04_parameterized_sizing.json"
        )

    def test_requirement_includes_120_kg_person_and_system_mass(self) -> None:
        self.assertEqual(self.scenario.requirements.maximum_person_mass_kg, 120.0)
        self.assertEqual(self.scenario.requirements.moving_mass_kg, 135.0)

    def test_candidate_clears_declared_development_checks(self) -> None:
        result = evaluate_design(self.scenario)
        self.assertTrue(result["development_checks_passed"], result)
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["hardware_prediction_gate_passed"])

    def test_single_line_transient_is_the_highest_force_case(self) -> None:
        result = evaluate_design(self.scenario)
        cases = {row["case"]: row for row in result["load_cases"]}
        transient = cases["single_line_conservative_transient"]
        normal = cases["normal_two_line_ascent"]
        self.assertGreater(transient["required_force_per_line_n"], normal["required_force_per_line_n"])
        self.assertAlmostEqual(transient["required_force_per_line_n"], 2188.346625)

    def test_full_drum_is_worst_for_torque_and_empty_drum_for_speed(self) -> None:
        result = evaluate_design(self.scenario)
        normal = result["load_cases"][0]["states"]
        empty, full = normal
        self.assertGreater(full["required_motor_current_a"], empty["required_motor_current_a"])
        self.assertGreater(empty["motor_speed_rpm"], full["motor_speed_rpm"])

    def test_changing_gear_ratio_changes_current_and_speed_without_code_change(self) -> None:
        original = evaluate_design(self.scenario)["load_cases"][0]["states"][0]
        changed = replace(
            self.scenario,
            gearbox=replace(self.scenario.gearbox, ratio=15.0),
        )
        adapted = evaluate_design(changed)["load_cases"][0]["states"][0]
        self.assertGreater(adapted["required_motor_current_a"], original["required_motor_current_a"])
        self.assertLess(adapted["motor_speed_rpm"], original["motor_speed_rpm"])

    def test_changing_person_mass_updates_force_and_can_fail_candidate(self) -> None:
        heavier = replace(
            self.scenario,
            requirements=replace(self.scenario.requirements, maximum_person_mass_kg=180.0),
        )
        original_force = evaluate_design(self.scenario)["load_cases"][0]["required_force_per_line_n"]
        heavier_result = evaluate_design(heavier)
        heavier_force = heavier_result["load_cases"][0]["required_force_per_line_n"]
        self.assertGreater(heavier_force, original_force)
        self.assertFalse(heavier_result["development_checks_passed"])

    def test_drum_capacity_adapts_to_geometry_and_cable_diameter(self) -> None:
        capacity = spool_capacity_m(self.scenario)
        thicker = replace(
            self.scenario,
            cable=replace(self.scenario.cable, diameter_m=0.008),
        )
        self.assertAlmostEqual(capacity, 76.34070148223198)
        self.assertLess(spool_capacity_m(thicker), capacity)

    def test_unknown_exact_inputs_stay_visible(self) -> None:
        result = evaluate_design(self.scenario)
        self.assertIn("harness.model_size_adjustment_and_3d_transform", result["unresolved_exact_inputs"])
        self.assertIn("launcher.geometry_energy_source_projectile_and_tether_path", result["unresolved_exact_inputs"])

    def test_invalid_geometry_is_rejected(self) -> None:
        with self.assertRaises(Stage04SizingError):
            replace(self.scenario.drum, core_radius_m=0.08)
        with self.assertRaises(Stage04SizingError):
            replace(self.scenario.cable, diameter_m=0.0)


if __name__ == "__main__":
    unittest.main()
