from __future__ import annotations

from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.anchor_a4_control import (  # noqa: E402
    AnchorA4Error,
    convergence_check,
    evaluate_acceptance,
    load_anchor_a4_scenario,
    run_all_cases,
    simulate_case,
)


class AnchorA4ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_anchor_a4_scenario(
            SIMULATION_ROOT / "scenarios" / "anchor_a4_remote_faults.json"
        )
        cls.results = run_all_cases(cls.scenario)

    def test_approved_dependency_timings_and_state_are_loaded(self) -> None:
        self.assertAlmostEqual(self.scenario.a2_flight_duration_s, 0.6444585143170751)
        self.assertAlmostEqual(self.scenario.a3_capture_duration_s, 0.15360000000000001)
        self.assertAlmostEqual(self.scenario.a3_paid_length_m, 8.835770414168403)
        self.assertAlmostEqual(self.scenario.a3_free_slack_m, 0.21369757960124502)

    def test_nominal_sequential_launches_reach_i1_hold(self) -> None:
        result = self.results["nominal_sequential_dual_capture"]
        row = result.summary
        self.assertEqual(row["final_global_state"], "I1_HOLD")
        self.assertTrue(row["both_receivers_qualified"])
        self.assertAlmostEqual(row["retraction_start_time_s"], 2.4)
        self.assertAlmostEqual(row["final_payload_height_m"], 0.4973272633136695)
        events = [(event["side"], event["event"]) for event in result.events]
        self.assertLess(events.index(("left", "receiver_qualified_output_stopped")), events.index(("right", "receiver_qualified_output_stopped")))
        self.assertLess(events.index(("right", "receiver_qualified_output_stopped")), events.index(("system", "rewind_authorized_i1_started")))

    def test_launch_commands_never_drive_rewind_motor(self) -> None:
        for result in self.results.values():
            before = [sample for sample in result.samples if not sample.retraction_started]
            self.assertTrue(before)
            self.assertEqual(max(abs(sample.phase_current_each_a) for sample in before), 0.0)

    def test_held_trigger_blocks_arming(self) -> None:
        row = self.results["trigger_held_during_arm"].summary
        self.assertEqual(row["system_fault"], "TRIGGER_RELEASE_REQUIRED")
        self.assertFalse(row["retraction_started"])
        self.assertEqual(row["final_left_state"], "SAFE")

    def test_misfire_reset_retry_is_deliberate_and_preserves_other_anchor(self) -> None:
        result = self.results["misfire_reset_retry_success"]
        self.assertTrue(result.summary["reset_completed"])
        self.assertEqual(result.summary["left_attempts"], 2)
        self.assertTrue(result.summary["retraction_started"])
        between = min(result.samples, key=lambda row: abs(row.time_s - 3.2))
        self.assertTrue(between.right_receiver_qualified)
        self.assertFalse(between.left_receiver_qualified)

    def test_partial_launch_cannot_software_reset(self) -> None:
        result = self.results["partial_launch_recovery_required"]
        self.assertEqual(result.summary["final_left_state"], "RECOVERY_REQUIRED")
        self.assertFalse(result.summary["reset_completed"])
        self.assertFalse(result.summary["retraction_started"])
        self.assertTrue(any(event["event"] == "reset_denied_physical_recovery_missing" for event in result.events))

    def test_snag_and_premature_contact_stop_output_and_block_rewind(self) -> None:
        for name in ("tether_snag_during_left_flight", "premature_contact_left"):
            result = self.results[name]
            self.assertEqual(result.summary["final_left_state"], "RECOVERY_REQUIRED")
            self.assertFalse(result.summary["retraction_started"])
            self.assertTrue(result.samples[-1].left_output_stopped)

    def test_contact_without_capture_is_not_qualification(self) -> None:
        row = self.results["left_contacts_but_does_not_capture"].summary
        self.assertFalse(row["both_receivers_qualified"])
        self.assertFalse(row["retraction_started"])
        self.assertEqual(row["final_right_state"], "READY_FOR_RETRACTION")

    def test_early_rewind_is_denied_without_poisoning_later_valid_request(self) -> None:
        result = self.results["accidental_rewind_during_flight"]
        denied = next(event for event in result.events if event["event"] == "rewind_denied_interlocks_not_satisfied")
        authorized = next(event for event in result.events if event["event"] == "rewind_authorized_i1_started")
        self.assertLess(denied["time_s"], authorized["time_s"])
        self.assertTrue(result.summary["retraction_started"])

    def test_stuck_capture_switch_is_rejected_by_state_disagreement(self) -> None:
        result = self.results["capture_switch_stuck_true"]
        self.assertTrue(any(event["event"] == "fault_CAPTURE_SENSOR_DISAGREEMENT" for event in result.events))
        self.assertFalse(result.summary["retraction_started"])

    def test_remote_timeout_prevents_any_launch(self) -> None:
        result = self.results["remote_loss_while_arming"]
        self.assertEqual(result.summary["system_fault"], "REMOTE_TIMEOUT")
        self.assertFalse(any(event["event"] == "physical_launch_command" for event in result.events))

    def test_i1_limits_are_preserved_after_authorization(self) -> None:
        row = self.results["nominal_sequential_dual_capture"].summary
        self.assertLess(row["peak_line_tension_each_n"], 2800.0)
        self.assertLess(row["peak_phase_current_each_a"], 100.0)
        self.assertLess(row["peak_battery_current_a"], 90.0)

    def test_step_refinement_and_acceptance(self) -> None:
        convergence = convergence_check(self.scenario)
        self.assertLessEqual(convergence["retraction_start_difference_s"], self.scenario.controller_period_s)
        self.assertLess(convergence["final_height_difference_m"], 1e-9)
        checks = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(checks.values()), checks)

    def test_invalid_time_step_is_rejected(self) -> None:
        case = self.scenario.cases[0]
        with self.assertRaises(AnchorA4Error):
            simulate_case(self.scenario, case, dt_s=0.003)


if __name__ == "__main__":
    unittest.main()
