from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.anchor_a1_launch import (  # noqa: E402
    AnchorA1Error,
    convergence_check,
    evaluate_acceptance,
    load_anchor_a1_scenario,
    run_all_cases,
    simulate_case,
    zero_tether_hand_check,
)


class AnchorA1LaunchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_anchor_a1_scenario(
            SIMULATION_ROOT / "scenarios" / "anchor_a1_launch.json"
        )
        cls.results = run_all_cases(cls.scenario)

    def test_total_moving_mass_is_160_kg(self) -> None:
        self.assertAlmostEqual(self.scenario.total_translating_mass_kg, 160.0)

    def test_nominal_flaked_rope_case_arrives(self) -> None:
        row = self.results["nominal_flaked_horizontal"].summary
        self.assertTrue(row["arrived"])
        self.assertAlmostEqual(row["arrival_time_s"], 0.6693, places=4)
        self.assertGreater(row["arrival_projectile_speed_m_per_s"], 13.0)
        self.assertLess(row["peak_projectile_tether_tension_n"], 120.0)

    def test_energy_and_horizontal_momentum_close(self) -> None:
        row = self.results["nominal_flaked_horizontal"].summary
        self.assertLess(row["maximum_absolute_energy_residual_j"], 0.001)
        self.assertLess(abs(row["final_axis_momentum_kg_m_per_s"]), 1e-9)

    def test_zero_tether_no_drag_case_matches_hand_solution(self) -> None:
        check = zero_tether_hand_check(self.scenario)
        self.assertLess(check["absolute_difference_m_per_s"], 0.001)
        self.assertLess(check["maximum_momentum_residual_kg_m_per_s"], 1e-9)

    def test_drag_sweep_is_monotonic(self) -> None:
        low = self.results["minimum_launch_drag"].summary
        high = self.results["maximum_launch_drag"].summary
        self.assertGreater(low["arrival_projectile_speed_m_per_s"], high["arrival_projectile_speed_m_per_s"])
        self.assertLess(low["guide_drag_work_j"], high["guide_drag_work_j"])

    def test_weak_launcher_stalls_without_becoming_a_contact(self) -> None:
        weak = self.results["insufficient_launcher_energy"].summary
        self.assertEqual(weak["terminal_state"], "STALLED_BEFORE_TARGET")
        self.assertFalse(weak["arrived"])
        self.assertLess(weak["maximum_relative_payout_m"], self.scenario.target_distance_m)

    def test_open_clutch_splits_stationary_and_rotating_inertias(self) -> None:
        nominal = self.results["nominal_flaked_horizontal"].summary
        self.assertEqual(nominal["motor_gearbox_side_peak_speed_rpm"], 0.0)
        self.assertGreater(nominal["peak_capstan_output_speed_rpm"], 4900.0)
        self.assertGreater(nominal["rotating_hardware_energy_j"], 18.0)

    def test_speed_screens_expose_commercial_clutch_and_storage_spool_failures(self) -> None:
        nominal = self.results["nominal_flaked_horizontal"].summary
        commercial = self.results["commercial_1000_rpm_clutch_reference"].summary
        spool = self.results["optional_high_speed_storage_spool"].summary
        self.assertTrue(nominal["capstan_speed_screen_passed"])
        self.assertFalse(commercial["capstan_speed_screen_passed"])
        self.assertFalse(spool["storage_spool_speed_screen_passed"])

    def test_target_distance_changes_without_code_change(self) -> None:
        case = next(row for row in self.scenario.cases if row.name == "nominal_flaked_horizontal")
        nearer = simulate_case(replace(self.scenario, target_distance_m=4.0), case)
        farther = self.results["nominal_flaked_horizontal"]
        self.assertLess(nearer.summary["arrival_time_s"], farther.summary["arrival_time_s"])
        self.assertLess(nearer.summary["guide_drag_work_j"], farther.summary["guide_drag_work_j"])

    def test_invalid_geometry_is_rejected(self) -> None:
        with self.assertRaises(AnchorA1Error):
            replace(self.scenario, target_distance_m=30.0)
        with self.assertRaises(AnchorA1Error):
            replace(self.scenario, capstan_radius_m=0.0)

    def test_time_step_converges_and_all_acceptance_checks_pass(self) -> None:
        convergence = convergence_check(self.scenario)
        self.assertLess(convergence["arrival_speed_difference_m_per_s"], 0.001)
        acceptance = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
