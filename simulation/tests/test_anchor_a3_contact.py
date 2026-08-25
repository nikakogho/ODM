from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.anchor_a3_contact import (  # noqa: E402
    AnchorA3Error,
    convergence_check,
    evaluate_acceptance,
    load_anchor_a3_scenario,
    run_all_cases,
    simulate_case,
)


class AnchorA3ContactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_anchor_a3_scenario(
            SIMULATION_ROOT / "scenarios" / "anchor_a3_contact_capture.json"
        )
        cls.results = run_all_cases(cls.scenario)

    def test_a2_impact_and_payout_handoff_is_preserved(self) -> None:
        self.assertAlmostEqual(self.scenario.normal_impact_speed_m_per_s, 10.6726402535)
        self.assertAlmostEqual(self.scenario.tangential_impact_speed_m_per_s, 1.0449149643)
        self.assertAlmostEqual(self.scenario.deployed_tether_length_m, 8.6189776940)
        self.assertAlmostEqual(self.scenario.payout_speed_m_per_s, 10.2619402430)

    def test_nominal_receiver_reaches_proved_i1_handoff(self) -> None:
        row = self.results["nominal_engineered_receiver"].summary
        self.assertEqual(row["terminal_state"], "READY_FOR_I1_HANDOFF")
        self.assertTrue(row["captured"])
        self.assertTrue(row["proof_passed"])
        self.assertLess(row["peak_keeper_force_n"], row["keeper_capacity_n"])
        self.assertFalse(row["structural_anchor_requirement_demonstrated"])

    def test_nominal_event_order_is_deterministic(self) -> None:
        events = [event["event"] for event in self.results["nominal_engineered_receiver"].events]
        expected = [
            "a2_impact_handoff", "keeper_depth_crossed", "positive_keeper_closed",
            "keeper_bearing_contact", "output_payout_stopped", "prescribed_receiver_proof_passed",
        ]
        self.assertEqual(events, expected)

    def test_flat_wall_bounces_and_never_captures(self) -> None:
        row = self.results["flat_wall_no_receiver"].summary
        self.assertEqual(row["terminal_state"], "BOUNCED_OR_RELEASED")
        self.assertFalse(row["captured"])
        self.assertLess(row["final_normal_velocity_m_per_s"], 0.0)

    def test_slow_keeper_misses_capture_window(self) -> None:
        row = self.results["keeper_too_slow"].summary
        self.assertEqual(row["terminal_state"], "BOUNCED_OR_RELEASED")
        self.assertFalse(row["captured"])

    def test_bad_offset_and_orientation_do_not_capture(self) -> None:
        self.assertFalse(self.results["outside_receiver_throat"].summary["captured"])
        self.assertFalse(self.results["bad_head_orientation"].summary["captured"])

    def test_weak_keeper_releases_under_proof(self) -> None:
        row = self.results["weak_keeper"].summary
        self.assertEqual(row["terminal_state"], "KEEPER_CAPACITY_EXCEEDED_RELEASED")
        self.assertGreaterEqual(row["peak_keeper_force_n"], row["keeper_capacity_n"])

    def test_excess_impact_speed_trips_receiver_capacity(self) -> None:
        row = self.results["receiver_impact_overload"].summary
        self.assertEqual(row["terminal_state"], "RECEIVER_IMPACT_OVERLOAD")
        self.assertGreater(row["peak_normal_contact_force_n"], self.scenario.receiver_impact_capacity_n)

    def test_no_output_brake_preserves_dangerous_rotating_state(self) -> None:
        row = self.results["no_output_brake"].summary
        self.assertEqual(row["terminal_state"], "CAPTURED_OUTPUT_STILL_MOVING")
        self.assertGreater(row["final_capstan_output_speed_rpm"], 1000.0)
        self.assertGreater(row["added_slack_after_impact_m"], 2.5)

    def test_output_brake_stops_without_erasing_added_slack(self) -> None:
        row = self.results["nominal_engineered_receiver"].summary
        self.assertEqual(row["final_capstan_output_speed_rpm"], 0.0)
        self.assertGreater(row["added_slack_after_impact_m"], 0.20)
        self.assertGreater(row["output_brake_work_j"], 9.0)

    def test_no_proof_load_remains_captured_unproven(self) -> None:
        row = self.results["no_proof_load"].summary
        self.assertEqual(row["terminal_state"], "CAPTURED_UNPROVEN")
        self.assertTrue(row["captured"])
        self.assertFalse(row["proof_passed"])

    def test_normal_impulse_momentum_ledger_closes(self) -> None:
        for result in self.results.values():
            self.assertLess(abs(result.summary["normal_momentum_residual_kg_m_per_s"]), 1e-10)

    def test_brake_force_changes_slack_without_code_change(self) -> None:
        case = next(c for c in self.scenario.cases if c.name == "nominal_engineered_receiver")
        stronger = simulate_case(self.scenario, replace(case, output_brake_force_n=120.0))
        baseline = self.results["nominal_engineered_receiver"]
        self.assertLess(stronger.summary["added_slack_after_impact_m"], baseline.summary["added_slack_after_impact_m"])

    def test_invalid_geometry_and_solver_are_rejected(self) -> None:
        with self.assertRaises(AnchorA3Error):
            replace(self.scenario, keeper_depth_m=0.06)
        with self.assertRaises(AnchorA3Error):
            replace(self.scenario, output_interval_s=0.000505)
        with self.assertRaises(AnchorA3Error):
            replace(self.scenario, capstan_radius_m=0.0)

    def test_convergence_and_all_acceptance_checks_pass(self) -> None:
        check = convergence_check(self.scenario)
        self.assertLess(check["peak_contact_force_difference_n"], 3.0)
        self.assertLess(check["peak_keeper_force_difference_n"], 0.01)
        acceptance = evaluate_acceptance(self.scenario, self.results)
        self.assertTrue(all(acceptance.values()), acceptance)


if __name__ == "__main__":
    unittest.main()
