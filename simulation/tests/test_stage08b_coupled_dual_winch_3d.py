from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage08b_coupled_dual_winch_3d import (  # noqa: E402
    Stage08BError,
    convergence_check,
    coordinate_rotation_check,
    evaluate_acceptance,
    load_stage08b_scenario,
    mirror_check,
    run_all_cases,
)


class Stage08BCoupledDualWinch3DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage08b_scenario(SIMULATION_ROOT / "scenarios" / "stage_08b_coupled_dual_winch_3d.json")
        cls.results = run_all_cases(cls.scenario)
        cls.convergence = convergence_check(cls.scenario, cls.results)

    def dynamic_results(self):
        return [result for result in self.results.values() if result.samples]

    def test_approved_stage08a_stage05_and_i1_dependencies_are_hash_fresh(self) -> None:
        self.assertTrue(all(self.scenario.mechanics_summary["acceptance"].values()))
        self.assertTrue(all(self.scenario.drive_summary["acceptance"].values()))
        self.assertTrue(all(self.scenario.i1_summary["acceptance"].values()))

    def test_nominal_two_axis_lift_reaches_target_and_holds(self) -> None:
        row = self.results["centered_nominal_coupled_lift"].summary
        self.assertEqual((row["terminal_state"], row["fault_code"]), ("HOLD", "NONE"))
        self.assertLess(row["target_com_error_m"], 0.025)
        self.assertAlmostEqual(row["final_left_retrieved_m"], row["final_right_retrieved_m"])

    def test_no_operational_case_contains_an_ideal_line_command(self) -> None:
        for result in self.dynamic_results():
            self.assertFalse(result.summary["ideal_rest_command_present"])
            initial_left = result.samples[0].left_rest_length_m
            initial_right = result.samples[0].right_rest_length_m
            for row in result.samples:
                self.assertAlmostEqual(row.left_rest_length_m, initial_left - row.left_retrieved_m)
                self.assertAlmostEqual(row.right_rest_length_m, initial_right - row.right_retrieved_m)

    def test_coordinate_rotation_preserves_the_full_coupled_result(self) -> None:
        row = coordinate_rotation_check(self.results)
        self.assertLess(row["final_com_rotation_error_m"], 0.0002)
        self.assertLess(row["peak_left_tension_difference_n"], 1.0)
        self.assertLess(row["peak_right_tension_difference_n"], 1.0)

    def test_out_of_plane_coupled_cases_are_mirrors(self) -> None:
        row = mirror_check(self.results)
        self.assertLess(row["final_z_sum_m"], 0.005)
        self.assertLess(row["peak_rotation_difference_rad"], 0.005)

    def test_one_axis_remote_or_encoder_fault_stops_both_axes(self) -> None:
        remote = self.results["right_remote_timeout"].summary
        encoder = self.results["right_encoder_stuck"].summary
        self.assertEqual((remote["terminal_state"], remote["fault_code"]), ("FAULT_STOP", "REMOTE_TIMEOUT"))
        self.assertEqual((encoder["terminal_state"], encoder["fault_code"]), ("FAULT_STOP", "ENCODER_DISAGREEMENT"))
        self.assertLess(remote["maximum_fault_target_progress_m"], 0.015)
        self.assertLess(encoder["maximum_fault_target_progress_m"], 0.015)

    def test_preheated_right_axis_derates_without_faking_the_left_axis(self) -> None:
        row = self.results["right_preheated_motor"].summary
        self.assertLess(row["minimum_right_current_limit_a"], row["minimum_left_current_limit_a"])
        self.assertAlmostEqual(row["minimum_right_current_limit_a"], 60.0, delta=0.1)

    def test_insufficient_right_traction_is_rejected_before_motion(self) -> None:
        result = self.results["right_insufficient_traction_preflight"]
        self.assertFalse(result.summary["feasible"])
        self.assertEqual(result.summary["terminal_state"], "PREFLIGHT_REJECTED")
        self.assertEqual(result.summary["fault_code"], "RIGHT_TRACTION_CAPACITY_BELOW_STATIC_LOAD")
        self.assertFalse(result.samples)

    def test_all_actuator_and_bus_limits_are_respected(self) -> None:
        d = self.scenario.drive
        for result in self.dynamic_results():
            row = result.summary
            self.assertLessEqual(row["peak_left_phase_current_a"], d.motor_phase_current_limit_a)
            self.assertLessEqual(row["peak_right_phase_current_a"], d.motor_phase_current_limit_a)
            self.assertLessEqual(row["peak_left_tension_n"], d.maximum_line_tension_n)
            self.assertLessEqual(row["peak_right_tension_n"], d.maximum_line_tension_n)
            self.assertGreaterEqual(row["minimum_bus_voltage_v"], d.esc_min_bus_voltage_v)
            self.assertLessEqual(row["maximum_bus_voltage_v"], d.esc_max_bus_voltage_v)

    def test_body_constraints_energy_and_electrical_ledgers_close(self) -> None:
        for result in self.dynamic_results():
            row = result.summary
            self.assertLess(row["maximum_joint_position_gap_m"], 0.0003)
            self.assertLess(row["maximum_joint_velocity_gap_m_per_s"], 0.003)
            self.assertLess(row["maximum_quaternion_norm_error"], 1e-8)
            self.assertLess(row["maximum_harness_force_closure_n"], 1e-6)
            self.assertLess(row["maximum_harness_moment_closure_n_m"], 1e-6)
            self.assertLess(row["maximum_mechanical_energy_residual_j"], 2.0)
            self.assertLess(row["maximum_electrical_bus_power_residual_w"], 1.0)

    def test_i1_absolute_path_is_not_silently_reset_into_incompatible_geometry(self) -> None:
        i1_length = self.scenario.i1.handoff.paid_out_length_m
        initial_path = self.results["centered_nominal_coupled_lift"].samples[0].left_geometric_length_m
        self.assertGreater(abs(i1_length - initial_path), 1.0)

    def test_invalid_coupling_is_rejected(self) -> None:
        with self.assertRaises(Stage08BError):
            replace(self.scenario, physics_dt_s=0.0007)
        with self.assertRaises(Stage08BError):
            replace(self.scenario, motion_start_s=0.20)

    def test_time_step_refinement_and_acceptance(self) -> None:
        self.assertLess(self.convergence["final_com_difference_m"], 0.003)
        self.assertLess(self.convergence["peak_tension_difference_n"], 12.0)
        acceptance = evaluate_acceptance(self.scenario, self.results, convergence=self.convergence)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
