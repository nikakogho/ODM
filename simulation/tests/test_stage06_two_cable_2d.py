from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage06_two_cable_2d import (  # noqa: E402
    Stage06Error,
    ballistic_hand_check,
    command_plan,
    convergence_check,
    evaluate_acceptance,
    load_stage06_scenario,
    pendulum_hand_check,
    run_all_cases,
    simulate_case,
    static_tensions,
)


class Stage06TwoCableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage06_scenario(
            SIMULATION_ROOT / "scenarios" / "stage_06_two_cable_2d.json"
        )
        cls.results = run_all_cases(cls.scenario)

    def test_120_kg_person_plus_allowance_remains_160_kg(self) -> None:
        self.assertEqual(self.scenario.mass_kg, 160.0)

    def test_initial_static_tensions_balance_gravity(self) -> None:
        tensions = static_tensions(self.scenario, (0.0, 0.0))
        self.assertIsNotNone(tensions)
        self.assertAlmostEqual(tensions[0], tensions[1])
        self.assertAlmostEqual(tensions[0], 877.1334412619324)

    def test_symmetric_lift_stays_on_axis_and_settles(self) -> None:
        row = self.results["symmetric_vertical_lift"].summary
        self.assertLess(row["maximum_absolute_x_m"], 1e-10)
        self.assertLess(row["target_position_error_m"], 1e-8)
        self.assertLess(row["peak_left_tension_n"], 1000.0)
        self.assertAlmostEqual(row["peak_left_tension_n"], row["peak_right_tension_n"])

    def test_mirrored_lateral_cases_swap_left_and_right(self) -> None:
        right = self.results["lateral_target_right"].summary
        left = self.results["lateral_target_left_mirror"].summary
        self.assertAlmostEqual(right["final_position_x_m"], -left["final_position_x_m"])
        self.assertAlmostEqual(right["final_position_y_m"], left["final_position_y_m"])
        self.assertAlmostEqual(right["peak_left_tension_n"], left["peak_right_tension_n"])

    def test_line_cut_becomes_single_line_swing_and_accounts_release_energy(self) -> None:
        cut = self.results["right_line_cut_during_lift"].summary
        self.assertTrue(cut["right_slack_ever"])
        self.assertGreater(cut["peak_speed_m_per_s"], 3.0)
        self.assertGreater(cut["cut_release_energy_j"], 3.0)
        self.assertLess(cut["maximum_absolute_energy_residual_j"], 0.1)

    def test_single_line_reduces_to_small_angle_pendulum(self) -> None:
        check = pendulum_hand_check(self.scenario, self.results["single_left_line_pendulum"])
        self.assertLess(check["absolute_error_s"], 0.001)

    def test_both_slack_reduces_to_ballistic_motion(self) -> None:
        result = self.results["both_lines_slack_ballistic"]
        check = ballistic_hand_check(self.scenario, result)
        self.assertLess(check["position_error_m"], 1e-10)
        self.assertTrue(result.summary["left_slack_ever"])
        self.assertTrue(result.summary["right_slack_ever"])

    def test_outside_tension_cone_is_rejected_not_faked(self) -> None:
        result = self.results["outside_tension_cone_target"]
        self.assertFalse(result.summary["feasible"])
        self.assertEqual(result.summary["terminal_state"], "INFEASIBLE_STATIC_TARGET")
        self.assertEqual(len(result.samples), 0)

    def test_reel_speed_tension_and_energy_boundaries_hold(self) -> None:
        for result in self.results.values():
            if not result.samples:
                continue
            self.assertLessEqual(result.summary["peak_commanded_reel_speed_m_per_s"], 0.15 + 1e-9)
            self.assertLessEqual(result.summary["peak_left_tension_n"], 3500.0)
            self.assertLessEqual(result.summary["peak_right_tension_n"], 3500.0)
            self.assertLess(result.summary["maximum_absolute_energy_residual_j"], 0.1)

    def test_anchor_geometry_changes_without_code_change(self) -> None:
        wider = replace(self.scenario, left_anchor_m=(-3.0, 4.0), right_anchor_m=(3.0, 4.0))
        case = next(row for row in wider.cases if row.name == "symmetric_vertical_lift")
        plan = command_plan(wider, case)
        result = simulate_case(wider, case)
        self.assertTrue(plan.feasible)
        self.assertLess(result.summary["target_position_error_m"], 0.01)
        self.assertNotAlmostEqual(plan.initial_rest_m[0], command_plan(self.scenario, case).initial_rest_m[0])

    def test_invalid_geometry_is_rejected(self) -> None:
        with self.assertRaises(Stage06Error):
            replace(self.scenario, right_anchor_m=self.scenario.left_anchor_m)
        with self.assertRaises(Stage06Error):
            replace(self.scenario, maximum_reel_speed_m_per_s=0.0)

    def test_convergence_and_all_acceptance_checks_pass(self) -> None:
        convergence = convergence_check(self.scenario)
        self.assertLess(convergence["final_position_difference_m"], 0.001)
        self.assertLess(convergence["peak_left_tension_difference_n"], 5.0)
        acceptance = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
