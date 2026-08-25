from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage04_architecture import (  # noqa: E402
    Stage04ArchitectureError,
    evaluate_architecture,
    load_stage04_architecture_scenario,
    storage_capacity_m,
    traction_capacity_n,
)


class Stage04ArchitectureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage04_architecture_scenario(
            SIMULATION_ROOT / "scenarios" / "stage_04b_feasible_architecture.json"
        )

    def test_realistic_mass_allowance_is_added_to_120_kg_person(self) -> None:
        self.assertEqual(self.scenario.maximum_person_mass_kg, 120.0)
        self.assertEqual(self.scenario.moving_mass_kg, 160.0)

    def test_constant_radius_architecture_clears_active_development_screen(self) -> None:
        result = evaluate_architecture(self.scenario)
        self.assertTrue(result["development_checks_passed"], result)
        self.assertTrue(result["architecture_feasible_in_principle"])
        self.assertFalse(result["hardware_prediction_gate_passed"])
        self.assertFalse(result["human_suspension_gate_passed"])

    def test_worst_case_is_single_line_transient(self) -> None:
        result = evaluate_architecture(self.scenario)
        cases = {case["case"]: case for case in result["load_cases"]}
        worst = cases["single_line_conservative_transient"]
        self.assertAlmostEqual(worst["required_line_force_n"], 2593.596)
        self.assertAlmostEqual(worst["required_gearbox_output_torque_n_m"], 77.80788)
        self.assertLess(worst["required_motor_current_a"], 80.0)

    def test_storage_radius_does_not_change_loaded_capstan_torque(self) -> None:
        baseline = evaluate_architecture(self.scenario)
        larger_storage = replace(self.scenario, storage_flange_radius_m=0.090)
        changed = evaluate_architecture(larger_storage)
        baseline_torques = [case["required_gearbox_output_torque_n_m"] for case in baseline["load_cases"]]
        changed_torques = [case["required_gearbox_output_torque_n_m"] for case in changed["load_cases"]]
        self.assertEqual(baseline_torques, changed_torques)
        self.assertGreater(storage_capacity_m(larger_storage), storage_capacity_m(self.scenario))

    def test_friction_sensitivity_exposes_low_friction_failure(self) -> None:
        result = evaluate_architecture(self.scenario)
        rows = {row["friction_coefficient"]: row for row in result["friction_sensitivity"]}
        self.assertFalse(rows[0.08]["clears_worst_active_case"])
        self.assertTrue(rows[0.12]["clears_worst_active_case"])
        self.assertGreater(traction_capacity_n(self.scenario), 2593.596)

    def test_battery_uses_cell_topology_and_keeps_voltage_headroom(self) -> None:
        result = evaluate_architecture(self.scenario)
        self.assertEqual(result["battery"]["topology"], "14S2P")
        self.assertAlmostEqual(result["battery"]["maximum_ocv_v"], 58.8)
        self.assertAlmostEqual(result["battery"]["cell_mass_only_kg"], 1.96)
        self.assertLess(result["battery"]["maximum_ocv_v"], self.scenario.esc_max_bus_voltage_v)
        self.assertTrue(result["checks"]["battery_series_count_respects_motor_published_range"])

    def test_invalid_storage_and_friction_are_rejected(self) -> None:
        with self.assertRaises(Stage04ArchitectureError):
            replace(self.scenario, storage_flange_radius_m=0.010)
        with self.assertRaises(Stage04ArchitectureError):
            traction_capacity_n(self.scenario, 0.0)


if __name__ == "__main__":
    unittest.main()
