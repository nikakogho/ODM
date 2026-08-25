from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.anchor_a5_dual_projectile_3d import (  # noqa: E402
    AnchorA5Error,
    convergence_check,
    coordinate_rotation_check,
    evaluate_acceptance,
    geometry_gate_activity_check,
    load_anchor_a5_scenario,
    mirror_check,
    planar_reduction_check,
    run_all_cases,
)


class AnchorA5DualProjectile3DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_anchor_a5_scenario(
            SIMULATION_ROOT / "scenarios" / "anchor_a5_dual_projectile_3d.json"
        )
        cls.results = run_all_cases(cls.scenario)
        cls.convergence = convergence_check(cls.scenario, cls.results)

    def test_approved_dependencies_are_loaded(self) -> None:
        self.assertTrue(all(self.scenario.a2_summary["acceptance"].values()))
        self.assertTrue(all(self.scenario.a3_summary["acceptance"].values()))
        self.assertTrue(all(self.scenario.a4_summary["acceptance"].values()))
        self.assertTrue(all(self.scenario.stage08b_summary["acceptance"].values()))

    def test_planar_limit_reproduces_a2_flight_and_a3_classification(self) -> None:
        row = planar_reduction_check(self.scenario, self.results)
        self.assertLess(row["contact_time_difference_s"], 2e-6)
        self.assertLess(row["contact_position_difference_m"], 2e-6)
        self.assertLess(row["impact_speed_difference_m_per_s"], 2e-6)
        self.assertTrue(row["a3_capture_classification_matches"])

    def test_nominal_sequential_dual_launch_produces_two_candidate_classifications(self) -> None:
        result = self.results["nominal_sequential_dual_capture_3d"]
        row = result.summary
        self.assertEqual(row["left_terminal_state"], "CANDIDATE_CAPTURE_CLASSIFIED")
        self.assertEqual(row["right_terminal_state"], "CANDIDATE_CAPTURE_CLASSIFIED")
        self.assertTrue(row["dual_capture_classified"])
        self.assertFalse(row["i2_handoff_ready"])
        self.assertFalse(row["i2_continuity_contract_complete"])
        events = {event["event"]: event["time_s"] for event in result.events}
        self.assertAlmostEqual(events["left_a1_muzzle_exit_handoff"], 0.0)
        self.assertAlmostEqual(events["right_a1_muzzle_exit_handoff"], 0.3)

    def test_contact_snapshot_is_actual_but_post_contact_values_are_estimates(self) -> None:
        row = self.results["nominal_sequential_dual_capture_3d"].summary
        for side in ("left", "right"):
            self.assertGreater(row[f"{side}_contact_paid_length_m"], 0.0)
            self.assertGreater(row[f"{side}_contact_payout_speed_m_per_s"], 0.0)
            self.assertEqual(len(row[f"{side}_contact_projectile_quaternion_wxyz"]), 4)
            self.assertEqual(len(row[f"{side}_contact_projectile_angular_velocity_rad_per_s"]), 3)
            self.assertEqual(len(row[f"{side}_contact_guide_position_m"]), 3)
            self.assertGreater(
                row[f"{side}_estimated_post_contact_paid_length_m"],
                row[f"{side}_estimated_post_contact_chord_m"],
            )
        self.assertTrue(row["post_contact_state_is_decoupled_a3_estimate"])

    def test_simultaneous_symmetric_launch_cancels_recoil_moment(self) -> None:
        row = self.results["simultaneous_symmetric_dual_capture_3d"].summary
        self.assertTrue(row["dual_capture_classified"])
        self.assertLess(row["peak_body_rotation_rad"], 1e-10)
        self.assertAlmostEqual(row["peak_left_tension_n"], row["peak_right_tension_n"])
        self.assertAlmostEqual(row["left_contact_time_s"], row["right_contact_time_s"], places=12)

    def test_sequential_launch_exposes_transient_body_rotation_and_cross_tether_load(self) -> None:
        sequential = self.results["nominal_sequential_dual_capture_3d"].summary
        simultaneous = self.results["simultaneous_symmetric_dual_capture_3d"].summary
        self.assertGreater(sequential["peak_body_rotation_rad"], 0.005)
        self.assertLess(sequential["peak_left_tension_n"], 20.0)
        self.assertLess(sequential["peak_right_tension_n"], 20.0)

    def test_coordinate_rotation_preserves_full_3d_result(self) -> None:
        row = coordinate_rotation_check(self.results)
        self.assertLess(row["final_body_position_difference_m"], 1e-10)
        self.assertLess(row["right_contact_position_difference_m"], 1e-10)
        self.assertLess(row["right_impact_speed_difference_m_per_s"], 1e-9)

    def test_left_right_outboard_aim_errors_are_exact_mirrors(self) -> None:
        row = mirror_check(self.results)
        self.assertTrue(row["terminal_states_match"])
        self.assertLess(row["contact_lateral_sum_m"], 1e-12)
        self.assertLess(row["contact_height_difference_m"], 1e-12)
        self.assertLess(row["contact_forward_difference_m"], 1e-12)
        self.assertLess(row["impact_speed_difference_m_per_s"], 1e-12)

    def test_crosswind_is_a_real_3d_miss_not_a_success_flag(self) -> None:
        positive = self.results["crosswind_positive_x_12mps"].summary
        negative = self.results["crosswind_negative_x_12mps_mirror"].summary
        self.assertFalse(positive["dual_capture_classified"])
        self.assertFalse(negative["dual_capture_classified"])
        self.assertNotEqual(positive["left_terminal_state"], "CANDIDATE_CAPTURE_CLASSIFIED")
        self.assertNotEqual(negative["right_terminal_state"], "CANDIDATE_CAPTURE_CLASSIFIED")

    def test_target_orientation_and_keeper_are_independent_capture_requirements(self) -> None:
        angled = self.results["right_target_yawed_30deg"].summary
        no_keeper = self.results["right_keeper_disabled"].summary
        self.assertNotEqual(angled["right_terminal_state"], "CANDIDATE_CAPTURE_CLASSIFIED")
        self.assertGreater(angled["right_incidence_deg"], 20.0)
        self.assertEqual(no_keeper["right_terminal_state"], "BOUNCED_OR_RELEASED")

    def test_tether_exhaustion_and_misfire_are_explicit(self) -> None:
        short = self.results["right_tether_exhausted_at_5m"].summary
        misfire = self.results["right_launcher_misfire"].summary
        self.assertEqual(short["right_terminal_state"], "TETHER_LIMIT_DETECTED_NO_STOP_LOAD_MODEL")
        self.assertEqual(misfire["right_terminal_state"], "MISFIRE")
        self.assertEqual(misfire["peak_right_tension_n"], 0.0)

    def test_quaternions_remain_normalized(self) -> None:
        for result in self.results.values():
            row = result.summary
            self.assertLess(row["maximum_quaternion_norm_error"], 1e-10)

    def test_each_declared_receiver_geometry_gate_changes_an_outcome(self) -> None:
        activity = geometry_gate_activity_check(self.scenario)
        self.assertTrue(all(activity.values()), activity)

    def test_invalid_geometry_and_solver_are_rejected(self) -> None:
        with self.assertRaises(AnchorA5Error):
            replace(self.scenario, physics_dt_s=0.0003)
        case = self.scenario.cases[0]
        with self.assertRaises(AnchorA5Error):
            replace(case, left_enabled=False, right_enabled=False)
        with self.assertRaises(AnchorA5Error):
            replace(case, right_total_tether_length_m=0.0)

    def test_time_step_refinement_and_all_acceptance_checks_pass(self) -> None:
        self.assertLess(self.convergence["right_contact_position_difference_m"], 1e-5)
        self.assertLess(self.convergence["peak_tension_difference_n"], 0.01)
        acceptance = evaluate_acceptance(
            self.scenario, self.results, convergence=self.convergence
        )
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
