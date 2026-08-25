from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage08a_multibody_3d import (  # noqa: E402
    Stage08AError,
    command_plan,
    convergence_check,
    coordinate_rotation_check,
    evaluate_acceptance,
    free_fall_hand_check,
    load_stage08a_scenario,
    run_all_cases,
    stage07_reduction_check,
)


class Stage08AMultibody3DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage08a_scenario(SIMULATION_ROOT / "scenarios" / "stage_08a_multibody_3d.json")
        cls.results = run_all_cases(cls.scenario)
        cls.convergence = convergence_check(cls.scenario, cls.results)

    def dynamic_summaries(self):
        return [result.summary for result in self.results.values() if result.samples]

    def test_mass_and_planar_inertias_preserve_stage07(self) -> None:
        self.assertEqual(self.scenario.total_mass_kg, 160.0)
        self.assertEqual(self.scenario.lower_inertia_local_kg_m2[2], 10.5)
        self.assertEqual(self.scenario.upper_inertia_local_kg_m2[2], 8.0)

    def test_planar_centered_and_shifted_cases_reduce_to_stage07(self) -> None:
        check = stage07_reduction_check(self.scenario, self.results)
        self.assertLess(check["centered_final_com_difference_m"], 0.003)
        self.assertLess(check["centered_peak_tension_difference_n"], 8.0)
        self.assertLess(check["shifted_final_com_difference_m"], 0.01)
        self.assertLess(check["shifted_peak_tension_difference_n"], 20.0)

    def test_coordinate_rotation_preserves_the_solution(self) -> None:
        check = coordinate_rotation_check(self.scenario, self.results)
        self.assertLess(check["final_com_rotation_error_m"], 1e-6)
        self.assertLess(check["peak_left_tension_difference_n"], 0.01)
        self.assertLess(check["peak_right_tension_difference_n"], 0.01)

    def test_out_of_plane_pickup_sweeps_are_mirrors(self) -> None:
        forward = self.results["right_pickup_forward_0_12m"].summary
        backward = self.results["right_pickup_backward_0_12m_mirror"].summary
        self.assertAlmostEqual(forward["final_com_z_m"], -backward["final_com_z_m"])
        self.assertAlmostEqual(forward["peak_relative_rotation_rad"], backward["peak_relative_rotation_rad"])
        self.assertGreater(forward["peak_out_of_plane_com_m"], 0.1)

    def test_generic_noncoplanar_two_cable_equilibrium_is_rejected(self) -> None:
        result = self.results["generic_noncoplanar_two_cable_equilibrium_rejected"]
        self.assertFalse(result.summary["feasible"])
        self.assertEqual(result.summary["terminal_state"], "INFEASIBLE_3D_FORCE_PLANE")
        self.assertFalse(result.samples)

    def test_ball_joint_constraint_and_quaternions_remain_bounded(self) -> None:
        for row in self.dynamic_summaries():
            self.assertLess(row["maximum_joint_position_gap_m"], 0.0002)
            self.assertLess(row["maximum_joint_velocity_gap_m_per_s"], 0.002)
            self.assertLess(row["maximum_quaternion_norm_error"], 1e-8)

    def test_harness_force_and_moment_splits_close(self) -> None:
        for row in self.dynamic_summaries():
            self.assertLess(row["maximum_harness_force_closure_n"], 1e-6)
            self.assertLess(row["maximum_harness_moment_closure_n_m"], 1e-6)

    def test_whole_body_momentum_and_energy_ledgers_close(self) -> None:
        for row in self.dynamic_summaries():
            self.assertLess(row["maximum_linear_momentum_residual_n_s"], 0.1)
            self.assertLess(row["maximum_angular_momentum_residual_n_m_s"], 0.1)
            self.assertLess(row["maximum_energy_residual_j"], 0.5)

    def test_free_fall_matches_analytic_three_dimensional_solution(self) -> None:
        check = free_fall_hand_check(self.scenario, self.results["free_fall_3d"])
        self.assertLess(check["position_error_m"], 1e-5)

    def test_torque_free_principal_axis_spin_preserves_momentum(self) -> None:
        result = self.results["torque_free_principal_axis_spin"]
        rates = [(row.lower_wz_rad_per_s, row.upper_wz_rad_per_s) for row in result.samples]
        self.assertLess(max(abs(lower - 0.3) + abs(upper - 0.3) for lower, upper in rates), 1e-8)
        self.assertLess(result.summary["maximum_angular_momentum_residual_n_m_s"], 0.001)

    def test_line_cut_is_explicit_and_the_surviving_line_is_bounded(self) -> None:
        result = self.results["right_line_cut_3d"]
        self.assertTrue(result.summary["right_line_slack_ever"])
        self.assertEqual(result.events[0]["event"], "right_line_disabled")
        self.assertLess(result.summary["peak_left_tension_n"], self.scenario.maximum_tension_n)

    def test_dimensions_and_geometry_remain_data_driven(self) -> None:
        case = next(row for row in self.scenario.cases if row.name == "planar_centered_stage07_reduction")
        moved = replace(self.scenario, left_upper_attachment_local_m=(-0.24, -0.15, 0.04))
        self.assertNotEqual(command_plan(moved, case).initial_rest_m, command_plan(self.scenario, case).initial_rest_m)

    def test_invalid_configuration_is_rejected(self) -> None:
        with self.assertRaises(Stage08AError):
            replace(self.scenario, upper_load_fraction=1.2)
        with self.assertRaises(Stage08AError):
            replace(self.scenario, lower_inertia_local_kg_m2=(0.0, 10.5, 10.5))
        with self.assertRaises(Stage08AError):
            replace(self.scenario, joint_limit_damping_local_n_m_s_per_rad=(-1.0, 1.0, 1.0))

    def test_time_step_refinement_and_all_acceptance_checks_pass(self) -> None:
        self.assertLess(self.convergence["final_com_difference_m"], 0.002)
        self.assertLess(self.convergence["peak_tension_difference_n"], 5.0)
        acceptance = evaluate_acceptance(self.scenario, self.results, convergence=self.convergence)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
