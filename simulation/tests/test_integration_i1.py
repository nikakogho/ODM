from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.integration_i1 import (  # noqa: E402
    IntegrationI1Error,
    convergence_check,
    evaluate_acceptance,
    load_i1_scenario,
    proof_interpretation,
    run_all_cases,
)


class IntegrationI1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.path = SIMULATION_ROOT / "scenarios" / "integration_i1_deployment_retraction.json"
        cls.scenario = load_i1_scenario(cls.path)
        cls.results = run_all_cases(cls.scenario)

    def test_exact_a3_handoff_is_inherited(self) -> None:
        s = self.scenario
        self.assertAlmostEqual(s.handoff.paid_out_length_m, 8.835770414168403, places=12)
        self.assertAlmostEqual(s.inherited_slack_m, 0.213697579568402, places=12)
        self.assertEqual(s.handoff.terminal_state, "READY_FOR_I1_HANDOFF")

    def test_nominal_event_order(self) -> None:
        names = [row["event"] for row in self.results["nominal_continuous_handoff"].events]
        required = [
            "a3_state_loaded_without_reset", "clutch_verified_locked",
            "slack_removed_line_contact", "actual_line_seat_load_reached",
            "seat_check_passed", "payload_liftoff", "initial_ascent_complete",
        ]
        self.assertEqual([names.index(name) for name in required], sorted(names.index(name) for name in required))

    def test_nominal_uses_actual_slack_then_lifts(self) -> None:
        row = self.results["nominal_continuous_handoff"].summary
        self.assertTrue(row["seat_check_completed"])
        self.assertTrue(row["initial_ascent_complete"])
        self.assertGreater(row["liftoff_time_s"], row["seat_check_time_s"])
        self.assertEqual(row["final_supervisor_state"], "HOLD")

    def test_nominal_limits(self) -> None:
        row = self.results["nominal_continuous_handoff"].summary
        self.assertLessEqual(row["peak_line_tension_n"], self.scenario.drive.maximum_line_tension_n)
        self.assertLessEqual(row["peak_phase_current_a"], self.scenario.drive.motor_phase_current_limit_a)
        self.assertFalse(row["limiter_tripped"])

    def test_moving_output_blocks_clutch(self) -> None:
        result = self.results["moving_output_rejected"]
        self.assertEqual(result.summary["fault_code"], "HANDOFF_OUTPUT_MOVING")
        self.assertFalse(any(sample.clutch_locked for sample in result.samples))

    def test_keeper_and_length_contract_faults(self) -> None:
        self.assertEqual(self.results["keeper_state_missing"].summary["fault_code"], "KEEPER_STATE_INVALID")
        self.assertEqual(self.results["manual_slack_reset_rejected"].summary["fault_code"], "HANDOFF_LENGTH_DISCONTINUITY")

    def test_remote_loss_stops_while_still_slack(self) -> None:
        row = self.results["remote_loss_during_pickup"].summary
        self.assertEqual(row["fault_code"], "REMOTE_TIMEOUT")
        self.assertGreater(row["final_remaining_slack_m"], 0.0)
        self.assertLess(row["final_payload_position_m"], 0.001)

    def test_keeper_release_is_detected_under_actual_load(self) -> None:
        row = self.results["receiver_releases_during_seat_check"].summary
        self.assertEqual(row["fault_code"], "KEEPER_OPEN_UNDER_LOAD")
        self.assertGreater(row["peak_line_tension_n"], self.scenario.receiver_release_detection_tension_n)

    def test_low_traction_is_rejected_preflight(self) -> None:
        row = self.results["insufficient_capstan_traction"].summary
        self.assertEqual(row["fault_code"], "TRACTION_CAPACITY_BELOW_STATIC_LOAD")
        self.assertLess(row["traction_capacity_n"], self.scenario.drive.moving_mass_kg * self.scenario.drive.gravity_m_per_s2)

    def test_proof_is_not_misrepresented(self) -> None:
        screen = proof_interpretation(self.scenario)
        self.assertTrue(screen["simultaneous_two_side_proof_would_lift"])
        self.assertGreater(screen["minimum_ground_friction_coefficient_for_unrestrained_one_side_proof"], 4.0)
        self.assertFalse(self.results["nominal_continuous_handoff"].summary["structural_requirement_demonstrated"])

    def test_convergence(self) -> None:
        row = convergence_check(self.scenario)
        self.assertLess(row["final_position_difference_m"], 0.003)
        self.assertLess(row["peak_tension_difference_n"], 10.0)
        self.assertLess(row["seat_check_time_difference_s"], 0.01)

    def test_all_acceptance_checks_pass(self) -> None:
        checks = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(checks.values()), checks)

    def test_invalid_a3_terminal_state_is_rejected(self) -> None:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data["handoff_contract"]["required_a3_terminal_state"] = "NOT_THE_SAVED_STATE"
        # Place the temporary file at the simulation root's scenario depth so relative dependencies resolve.
        temp_path = self.path.parent / "_temporary_bad_i1.json"
        try:
            temp_path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(IntegrationI1Error):
                load_i1_scenario(temp_path)
        finally:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
