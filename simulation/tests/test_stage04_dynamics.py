from __future__ import annotations

from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage04_dynamics import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    load_stage04_dynamics_scenario,
    moving_engagement_is_rejected,
    run_all_cases,
    storage_radius_m,
)


class Stage04DynamicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage04_dynamics_scenario(
            SIMULATION_ROOT / "scenarios" / "stage_04c_traction_dynamics.json"
        )
        cls.results = run_all_cases(cls.scenario)

    def test_real_component_class_ratings_are_represented(self) -> None:
        self.assertEqual(self.scenario.clutch_rated_torque_n_m, 250.0)
        self.assertEqual(self.scenario.brake_rated_input_torque_n_m, 9.8)
        self.assertEqual(self.scenario.torque_limiter_input_setting_n_m, 6.5)
        self.assertGreater(self.scenario.brake_output_torque_n_m, 140.0)
        self.assertEqual(self.scenario.gearbox_max_torque_n_m, 192.0)

    def test_nominal_case_engages_takes_up_slack_and_lifts(self) -> None:
        result = self.results["nominal_takeup_and_ascent"]
        names = [event["event"] for event in result.events]
        self.assertIn("clutch_locked", names)
        self.assertIn("line_taut", names)
        self.assertIn("payload_lift_off", names)
        self.assertFalse(result.summary["limiter_tripped"])
        self.assertGreater(result.summary["final_payload_position_m"], 0.5)

    def test_clutch_rejects_engagement_while_moving(self) -> None:
        self.assertTrue(moving_engagement_is_rejected(self.scenario))

    def test_low_friction_case_slips_and_does_not_lift(self) -> None:
        summary = self.results["low_friction_contamination"].summary
        self.assertGreater(summary["accumulated_slip_m"], 0.1)
        self.assertLess(summary["final_payload_position_m"], 0.05)

    def test_power_loss_applies_brake_and_stops(self) -> None:
        result = self.results["power_loss_fail_safe_stop"]
        names = [event["event"] for event in result.events]
        self.assertIn("power_loss", names)
        self.assertIn("capstan_stopped", names)
        self.assertLessEqual(result.summary["drop_after_fault_m"], 0.10)
        self.assertLessEqual(abs(result.summary["final_payload_velocity_m_per_s"]), 0.02)

    def test_snag_trips_load_disconnecting_limiter(self) -> None:
        result = self.results["snag_torque_limiter_trip"]
        names = [event["event"] for event in result.events]
        self.assertIn("line_snag", names)
        self.assertIn("torque_limiter_tripped", names)
        self.assertTrue(result.summary["limiter_tripped"])

    def test_storage_radius_changes_without_changing_capstan_radius(self) -> None:
        start = storage_radius_m(self.scenario, 0.0)
        later = storage_radius_m(self.scenario, 10.0)
        self.assertGreater(later, start)
        self.assertEqual(self.scenario.capstan_radius_m, 0.030)

    def test_all_declared_acceptance_checks_pass(self) -> None:
        checks = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(checks.values()), checks)

    def test_time_step_refinement_is_converging(self) -> None:
        convergence = convergence_check(self.scenario)
        self.assertLess(
            convergence["base_to_fine_final_position_m"], 1e-4
        )
        self.assertLess(
            convergence["base_to_fine_peak_tension_n"], 1.0
        )


if __name__ == "__main__":
    unittest.main()
