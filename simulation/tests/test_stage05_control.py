from __future__ import annotations

from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage05_control import (  # noqa: E402
    convergence_check,
    evaluate_acceptance,
    external_backdrive_screen,
    load_stage05_scenario,
    run_all_cases,
)


class Stage05ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_stage05_scenario(
            SIMULATION_ROOT / "scenarios" / "stage_05_controller_thermal.json"
        )
        cls.results = run_all_cases(cls.scenario)

    def test_pack_is_14s2p(self) -> None:
        self.assertEqual((self.scenario.battery_series, self.scenario.battery_parallel), (14, 2))
        self.assertAlmostEqual(self.scenario.battery_full_ocv_v, 58.8)

    def test_nominal_cycle_lifts_descends_regeneratively_and_holds(self) -> None:
        result = self.results["nominal_ascent_and_regen_stop"].summary
        self.assertEqual((result["fault_code"], result["final_supervisor_state"]), ("NONE", "HOLD"))
        self.assertGreater(result["final_payload_position_m"], 1.0)
        self.assertGreater(result["regenerated_energy_j"], 100.0)
        self.assertLessEqual(result["peak_battery_regen_current_a"], self.scenario.battery_regen_limit_a)

    def test_remote_and_encoder_faults_stop(self) -> None:
        remote = self.results["remote_heartbeat_loss"].summary
        encoder = self.results["capstan_encoder_stuck"].summary
        self.assertEqual(remote["fault_code"], "REMOTE_TIMEOUT")
        self.assertEqual(encoder["fault_code"], "ENCODER_DISAGREEMENT")
        self.assertTrue(remote["stopped_event"])
        self.assertTrue(encoder["stopped_event"])

    def test_hidden_snag_uses_mechanical_limiter(self) -> None:
        snag = self.results["tension_sensor_stuck_low_during_snag"].summary
        self.assertEqual(snag["fault_code"], "TORQUE_LIMITER_TRIP")
        self.assertTrue(snag["limiter_tripped"])
        self.assertTrue(snag["stopped_event"])
        self.assertLess(snag["peak_line_tension_n"], 3500.0)

    def test_full_pack_refuses_regen_and_uses_brake(self) -> None:
        full = self.results["full_battery_regen_unavailable"].summary
        self.assertEqual(full["fault_code"], "REGEN_UNAVAILABLE")
        self.assertGreater(full["brake_energy_j"], 30.0)
        self.assertLess(full["drop_after_fault_m"], 0.05)

    def test_preheated_motor_derates_current(self) -> None:
        hot = self.results["preheated_motor_derating"].summary
        self.assertEqual(hot["minimum_derated_current_limit_a"], 60.0)
        self.assertLess(hot["minimum_derated_current_limit_a"], self.scenario.motor_phase_current_limit_a)

    def test_external_shock_is_not_credited_to_input_limiter(self) -> None:
        screen = external_backdrive_screen(self.scenario)
        self.assertFalse(screen["input_limiter_can_intercept"])
        self.assertFalse(screen["within_250_n_m_clutch_factored_working_capacity"])
        self.assertAlmostEqual(screen["required_clutch_rating_for_line_operating_limit_at_1_5_factor_n_m"], 308.909475)

    def test_time_step_refinement_is_small(self) -> None:
        convergence = convergence_check(self.scenario)
        self.assertLess(convergence["final_position_difference_m"], 0.002)
        self.assertLess(convergence["peak_tension_difference_n"], 5.0)
        self.assertLess(convergence["peak_motor_temperature_difference_deg_c"], 0.05)

    def test_all_acceptance_checks_pass(self) -> None:
        acceptance = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
