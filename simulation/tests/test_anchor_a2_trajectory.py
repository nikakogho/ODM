from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import math
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.anchor_a2_trajectory import (  # noqa: E402
    AnchorA2Error,
    convergence_check,
    evaluate_acceptance,
    load_anchor_a2_scenario,
    mirror_check,
    run_all_cases,
    simulate_case,
    vacuum_ballistic_check,
)


class AnchorA2TrajectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_anchor_a2_scenario(
            SIMULATION_ROOT / "scenarios" / "anchor_a2_trajectory.json"
        )
        cls.results = run_all_cases(cls.scenario)

    def test_a1_handoff_values_are_preserved(self) -> None:
        self.assertAlmostEqual(self.scenario.projectile_exit_speed_m_per_s, 15.4199422083)
        self.assertAlmostEqual(self.scenario.payout_exit_speed_m_per_s, 15.4637652636)
        self.assertAlmostEqual(self.scenario.deployed_exit_length_m, 0.4569345600)

    def test_nominal_intersects_finite_target_but_not_capture(self) -> None:
        row = self.results["nominal_33_5_degree"].summary
        self.assertEqual(row["terminal_state"], "TARGET_INTERSECTION_NO_CAPTURE_MODEL")
        self.assertTrue(row["target_intersection"])
        self.assertFalse(row["capture_claimed"])
        self.assertAlmostEqual(row["terminal_x_m"], 8.0 - self.scenario.projectile_radius_m, places=9)
        self.assertGreaterEqual(row["target_plane_y_m"], 4.3 - self.scenario.projectile_radius_m)
        self.assertLessEqual(row["target_plane_y_m"], 4.7 + self.scenario.projectile_radius_m)

    def test_under_and_over_aim_are_distinct_geometric_misses(self) -> None:
        self.assertEqual(self.results["low_27_degree"].summary["terminal_state"], "MISSED_TARGET_LOW")
        self.assertEqual(self.results["high_40_degree"].summary["terminal_state"], "MISSED_TARGET_HIGH")

    def test_obstacle_preempts_target(self) -> None:
        row = self.results["midcourse_obstacle"].summary
        self.assertEqual(row["terminal_state"], "OBSTACLE_INTERSECTION")
        self.assertLess(row["terminal_x_m"], self.scenario.target_x_m)

    def test_short_tether_exhaustion_is_not_target_contact(self) -> None:
        row = self.results["five_metre_tether"].summary
        self.assertEqual(row["terminal_state"], "TETHER_EXHAUSTED_BEFORE_TARGET")
        self.assertFalse(row["target_intersection"])
        self.assertAlmostEqual(row["maximum_deployed_tether_m"], 5.0)

    def test_larger_aerodynamic_drag_reduces_arrival_speed(self) -> None:
        nominal = self.results["nominal_33_5_degree"].summary
        large = self.results["large_projectile_drag"].summary
        self.assertLess(large["terminal_speed_m_per_s"], nominal["terminal_speed_m_per_s"])
        self.assertGreater(large["maximum_projectile_drag_n"], nominal["maximum_projectile_drag_n"])

    def test_vacuum_no_tether_matches_analytic_ballistic_solution(self) -> None:
        check = vacuum_ballistic_check(self.scenario)
        self.assertLess(check["absolute_difference_m"], 1e-7)
        row = self.results["vacuum_no_tether"].summary
        self.assertEqual(row["peak_tether_tension_n"], 0.0)
        self.assertEqual(row["peak_capstan_output_speed_rpm"], 0.0)

    def test_zero_gravity_mirror_symmetry(self) -> None:
        check = mirror_check(self.scenario)
        self.assertLess(check["absolute_difference_m"], 1e-12)

    def test_reduced_tether_outputs_are_physical_and_explicit(self) -> None:
        row = self.results["nominal_33_5_degree"].summary
        self.assertGreater(row["peak_tether_tension_n"], 0.0)
        self.assertGreater(row["maximum_estimated_sag_m"], 0.0)
        self.assertLess(row["maximum_sag_to_chord_ratio"], 0.10)
        self.assertTrue(math.isfinite(row["maximum_tether_drag_n"]))

    def test_target_distance_adapts_without_equation_changes(self) -> None:
        case = next(c for c in self.scenario.cases if c.name == "nominal_33_5_degree")
        near = simulate_case(replace(self.scenario, target_x_m=4.0), case)
        far = self.results["nominal_33_5_degree"]
        self.assertLess(near.summary["terminal_time_s"], far.summary["terminal_time_s"])
        self.assertLess(near.summary["maximum_deployed_tether_m"], far.summary["maximum_deployed_tether_m"])

    def test_invalid_geometry_and_solver_settings_are_rejected(self) -> None:
        with self.assertRaises(AnchorA2Error):
            replace(self.scenario, total_tether_length_m=0.4)
        with self.assertRaises(AnchorA2Error):
            replace(self.scenario, output_interval_s=0.00105)
        with self.assertRaises(AnchorA2Error):
            replace(self.scenario, capstan_radius_m=0.0)

    def test_time_step_converges_and_all_acceptance_checks_pass(self) -> None:
        check = convergence_check(self.scenario)
        self.assertLess(check["target_y_difference_m"], 1e-7)
        self.assertLess(check["terminal_speed_difference_m_per_s"], 1e-7)
        acceptance = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
