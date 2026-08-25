from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage07_articulated_body_2d import (  # noqa: E402
    Stage07Error,
    command_plan,
    convergence_check,
    evaluate_acceptance,
    free_fall_hand_check,
    load_stage07_scenario,
    run_all_cases,
    simple_pendulum_benchmark,
    simulate_case,
    stage06_reduction_check,
)


class Stage07ArticulatedBodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage07_scenario(SIMULATION_ROOT / "scenarios" / "stage_07_articulated_body_2d.json")
        cls.results = run_all_cases(cls.scenario)
        cls.convergence = convergence_check(cls.scenario, cls.results)

    def test_segment_masses_preserve_worst_case_design_mass(self) -> None:
        self.assertEqual(self.scenario.total_mass_kg, 160.0)

    def test_com_attachment_reduces_to_stage06(self) -> None:
        check = stage06_reduction_check(self.scenario, self.results["com_attachment_stage06_reduction"])
        self.assertLess(check["final_position_difference_m"], 1e-9)
        self.assertLess(check["peak_left_tension_difference_n"], 0.1)

    def test_centered_harness_preserves_symmetry(self) -> None:
        row = self.results["centered_harness_vertical_lift"].summary
        self.assertLess(abs(row["final_com_x_m"]), 1e-10)
        self.assertLess(abs(row["peak_absolute_upper_angle_rad"]), 1e-10)
        self.assertLess(row["target_com_error_m"], 1e-8)

    def test_horizontal_pickup_sweeps_are_exact_mirrors(self) -> None:
        right = self.results["pickup_shift_right_0_12m"].summary
        left = self.results["pickup_shift_left_0_12m_mirror"].summary
        self.assertAlmostEqual(right["final_com_x_m"], -left["final_com_x_m"])
        self.assertAlmostEqual(right["final_upper_angle_rad"], -left["final_upper_angle_rad"])
        self.assertAlmostEqual(right["peak_left_tension_n"], left["peak_right_tension_n"])

    def test_pickup_location_changes_loads_without_code_change(self) -> None:
        centered = self.results["centered_harness_vertical_lift"].summary
        shifted = self.results["pickup_shift_right_0_12m"].summary
        raised = self.results["pickup_raised_0_20m"].summary
        self.assertGreater(abs(shifted["peak_joint_force_n"] - centered["peak_joint_force_n"]), 10.0)
        self.assertGreater(abs(raised["peak_left_tension_n"] - centered["peak_left_tension_n"]), 1.0)

    def test_harness_force_split_preserves_resultant(self) -> None:
        for result in self.results.values():
            self.assertLess(result.summary["maximum_harness_wrench_closure_n"], 1e-6)
            self.assertLess(result.summary["maximum_harness_moment_closure_n_m"], 1e-6)

    def test_linear_angular_momentum_and_energy_ledgers_close(self) -> None:
        for result in self.results.values():
            self.assertLess(result.summary["maximum_linear_momentum_residual_n_s"], 0.05)
            self.assertLess(result.summary["maximum_angular_momentum_residual_n_m_s"], 0.5)
            self.assertLess(result.summary["maximum_energy_residual_j"], 0.5)

    def test_shifted_force_balance_is_not_mislabeled_as_static_equilibrium(self) -> None:
        centered = self.results["centered_harness_vertical_lift"].summary
        shifted = self.results["pickup_shift_right_0_12m"].summary
        self.assertTrue(centered["initial_rotational_equilibrium"])
        self.assertFalse(shifted["initial_rotational_equilibrium"])
        self.assertGreater(abs(shifted["initial_upper_angular_acceleration_rad_per_s2"]), 1.0)

    def test_free_fall_matches_hand_solution_without_pose_change(self) -> None:
        result = self.results["free_fall_articulated_body"]
        self.assertLess(free_fall_hand_check(self.scenario, result)["position_error_m"], 1e-10)
        self.assertLess(result.summary["peak_absolute_relative_joint_angle_rad"], 1e-10)

    def test_pendulum_benchmark_matches_small_angle_period(self) -> None:
        self.assertLess(simple_pendulum_benchmark(self.scenario)["absolute_error_s"], 0.001)

    def test_line_cut_is_explicit_and_produces_rotation(self) -> None:
        result = self.results["right_line_cut_centered_harness"]
        self.assertTrue(result.summary["right_line_slack_ever"])
        self.assertGreater(result.summary["peak_absolute_upper_angle_rad"], 0.01)
        self.assertEqual(result.events[0]["event"], "right_line_disabled")

    def test_nominal_sweeps_respect_line_and_joint_boundaries(self) -> None:
        for name in ("centered_harness_vertical_lift", "pickup_shift_right_0_12m", "pickup_shift_left_0_12m_mirror", "pickup_raised_0_20m"):
            row = self.results[name].summary
            self.assertLess(max(row["peak_left_tension_n"], row["peak_right_tension_n"]), self.scenario.maximum_tension_n)
            self.assertLess(row["peak_absolute_relative_joint_angle_rad"], self.scenario.joint_limit_rad)

    def test_exact_dimensions_remain_parameterized(self) -> None:
        case = next(row for row in self.scenario.cases if row.name == "centered_harness_vertical_lift")
        moved = replace(self.scenario, left_upper_attachment_m=(-0.24, -0.15))
        self.assertNotEqual(command_plan(moved, case).initial_rest_m, command_plan(self.scenario, case).initial_rest_m)

    def test_invalid_configuration_is_rejected(self) -> None:
        with self.assertRaises(Stage07Error):
            replace(self.scenario, upper_load_fraction=1.2)
        with self.assertRaises(Stage07Error):
            replace(self.scenario, upper_inertia_kg_m2=0.0)
        case = next(row for row in self.scenario.cases if row.name == "centered_harness_vertical_lift")
        with self.assertRaises(Stage07Error):
            simulate_case(self.scenario, case, dt_s=0.003)

    def test_convergence_and_acceptance(self) -> None:
        convergence = self.convergence
        self.assertLess(convergence["final_com_difference_m"], 0.001)
        self.assertLess(convergence["peak_tension_difference_n"], 5.0)
        self.assertLess(convergence["peak_joint_force_difference_n"], 5.0)
        acceptance = evaluate_acceptance(self.scenario, self.results, convergence=convergence)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
