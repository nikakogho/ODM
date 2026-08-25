from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import unittest

from simulation.src.odm_sim import stage08a_multibody_3d as body3d
from simulation.src.odm_sim.anchor_a5b_continuous_capture_3d import (
    AnchorA5BError,
    anchor_geometry_report,
    initial_handoff_report,
    initial_launch_momentum_report,
    initialize_i2_zero_duration,
    export_i2_zero_duration,
    load_i2_runtime_state,
    load_scenario,
    simulate_case,
    snapshot_differences,
    validate_i2_snapshot,
)


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "anchor_a5b_continuous_capture_proof_3d.json"


def _resign(snapshot: dict) -> None:
    snapshot.pop("integrity_sha256", None)
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    snapshot["integrity_sha256"] = hashlib.sha256(encoded).hexdigest()


class AnchorA5BContinuousCouplingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_scenario(SCENARIO)
        cls.nominal = simulate_case(cls.scenario, cls.scenario.cases[0])
        cls.fine = simulate_case(
            cls.scenario, cls.scenario.cases[0],
            flight_dt_s=0.5 * cls.scenario.flight_dt_s,
            contact_dt_s=0.5 * cls.scenario.contact_dt_s,
            proof_dt_s=0.5 * cls.scenario.proof_dt_s,
        )
        cls.faults = {
            case.name: simulate_case(cls.scenario, case)
            for case in cls.scenario.cases[1:]
        }

    def test_nominal_reaches_real_i2_snapshot(self) -> None:
        self.assertEqual(self.nominal.summary["terminal_state"], "READY_FOR_I2_SNAPSHOT")
        self.assertTrue(self.nominal.summary["ready_for_i2_snapshot"])
        self.assertIsNotNone(self.nominal.snapshot)

    def test_current_state_and_full_hold_window_are_actually_settled(self) -> None:
        metrics = self.nominal.summary["settling_metrics"]
        window = self.nominal.summary["settling_window"]
        self.assertIsNotNone(window)
        self.assertLessEqual(
            metrics["body"]["maximum_segment_angular_speed_rad_per_s"],
            self.scenario.proof_max_body_angular_speed_rad_per_s,
        )
        for side in ("left", "right"):
            row = metrics["projectiles"][side]
            self.assertLessEqual(row["angular_speed_rad_per_s"], self.scenario.proof_max_projectile_angular_speed_rad_per_s)
            self.assertLessEqual(row["angular_acceleration_rad_per_s2"], self.scenario.proof_max_projectile_angular_acceleration_rad_per_s2)
            self.assertLessEqual(row["retained_contact_speed_m_per_s"], self.scenario.proof_max_contact_speed_m_per_s)
            self.assertGreaterEqual(row["angular_stop_margin_rad"], self.scenario.retained_min_stop_margin_rad)
            self.assertLessEqual(window["tension_span_n"][side], self.scenario.proof_max_tension_span_n)
            receiver = self.nominal.snapshot["sides"][side]["receiver"]
            self.assertTrue(receiver["entry_geometry_eligible"])
            self.assertTrue(receiver["currently_seated"])

    def test_a1_to_3d_handoff_has_no_geometry_or_rate_reset(self) -> None:
        report = initial_handoff_report(self.scenario)
        for side in ("left", "right"):
            with self.subTest(side=side):
                self.assertAlmostEqual(report[side]["chord_m"], self.scenario.deployed_length_m, places=10)
                self.assertAlmostEqual(report[side]["radial_speed_m_per_s"], report[side]["payout_speed_m_per_s"], places=10)
                self.assertAlmostEqual(report[side]["tension_n"], self.scenario.exit_tension_n, places=8)

    def test_simultaneous_launch_impulse_closes_linear_and_angular_momentum(self) -> None:
        report = initial_launch_momentum_report(self.scenario)
        self.assertLess(report["linear_momentum_residual_n_s"], 1e-10)
        self.assertLess(report["angular_momentum_residual_n_m_s"], 1e-10)

    def test_operational_proof_is_not_mislabeled_structural_proof(self) -> None:
        self.assertTrue(self.nominal.summary["operational_seat_proof_passed"])
        self.assertFalse(self.nominal.summary["structural_proof_passed"])
        self.assertFalse(self.nominal.snapshot["supervisor"]["structural_proof_passed"])

    def test_event_sequence_is_physical(self) -> None:
        names = [event["event"] for event in self.nominal.events]
        milestones = [
            "left_receiver_first_contact", "left_positive_keeper_closed",
            "left_catch_brake_output_stopped", "both_common_drivetrain_clutches_locked",
            "both_spring_applied_holding_brakes_engaged",
            "motor_generated_operational_seat_proof_passed",
        ]
        indices = [names.index(name) for name in milestones]
        self.assertEqual(indices, sorted(indices))

    def test_receiver_and_projectile_impulses_are_equal_and_opposite(self) -> None:
        self.assertLess(self.nominal.summary["receiver_contact_reaction_closure_n_s"], 1e-12)

    def test_tether_forces_are_internal_equal_and_opposite(self) -> None:
        self.assertLess(self.nominal.summary["maximum_internal_line_force_closure_n"], 1e-9)

    def test_global_momentum_ledgers_are_diagnostic_not_an_acceptance_claim(self) -> None:
        self.assertIn("global_linear_momentum_residual_n_s", self.nominal.summary)
        self.assertIn("global_angular_momentum_residual_n_m_s", self.nominal.summary)
        self.assertNotIn("global_linear_and_angular_momentum_ledgers_are_bounded", self.nominal.summary)

    def test_stage8_ball_joint_remains_closed(self) -> None:
        self.assertLess(self.nominal.summary["maximum_joint_position_gap_m"], 1e-8)
        self.assertLess(self.nominal.summary["maximum_joint_velocity_gap_m_per_s"], 1e-7)

    def test_simultaneous_case_remains_mirror_symmetric(self) -> None:
        left, right = self.nominal.summary["left_tension_n"], self.nominal.summary["right_tension_n"]
        self.assertLess(abs(left - right), 1e-4)
        self.assertLess(abs(self.nominal.summary["left_peak_contact_n"] - self.nominal.summary["right_peak_contact_n"]), 1e-3)

    def test_nominal_orientation_has_at_least_two_degree_gate_margin(self) -> None:
        self.assertLessEqual(self.nominal.summary["left_contact_geometry"]["alignment_deg"], 18.0)
        self.assertLessEqual(self.nominal.summary["right_contact_geometry"]["alignment_deg"], 18.0)

    def test_separate_flight_and_contact_refinement_converges(self) -> None:
        self.assertEqual(self.fine.summary["terminal_state"], "READY_FOR_I2_SNAPSHOT")
        def event_time(result, name):
            return next(float(event["time_s"]) for event in result.events if event["event"] == name)
        self.assertLess(
            abs(event_time(self.fine, "left_receiver_first_contact") - event_time(self.nominal, "left_receiver_first_contact")),
            0.002,
        )
        self.assertLess(
            abs(self.fine.summary["left_peak_contact_n"] - self.nominal.summary["left_peak_contact_n"])
            / self.nominal.summary["left_peak_contact_n"],
            0.02,
        )
        self.assertLess(abs(self.fine.summary["left_tension_n"] - self.nominal.summary["left_tension_n"]), 1.0)
        self.assertLess(
            abs(
                self.fine.summary["settling_metrics"]["projectiles"]["left"]["current_axis_misalignment_rad"]
                - self.nominal.summary["settling_metrics"]["projectiles"]["left"]["current_axis_misalignment_rad"]
            ),
            math.radians(0.5),
        )

    def test_canonical_cable_uses_ea_over_paid_length(self) -> None:
        cable = self.scenario.cable
        self.assertAlmostEqual(cable.stiffness_n_per_m(25.0), 100000.0)
        self.assertAlmostEqual(cable.stiffness_n_per_m(8.0), 312500.0)
        self.assertEqual(cable.component_id, self.nominal.summary["cable_component_id"])

    def test_legacy_a5_3mm_identity_is_not_reused(self) -> None:
        a5 = json.loads((ROOT / "scenarios" / "anchor_a5_dual_projectile_3d.json").read_text(encoding="utf-8"))
        self.assertEqual(a5["reduced_tether"]["diameter"]["value"], 0.003)
        self.assertEqual(self.scenario.cable.diameter_m, 0.005)
        self.assertNotEqual(a5["reduced_tether"]["diameter"]["value"], self.scenario.cable.diameter_m)

    def test_actual_wall_geometry_exposes_forward_force(self) -> None:
        report = anchor_geometry_report(self.scenario)
        self.assertGreater(report["net_forward_force_at_vertical_support_n"], 3700.0)
        self.assertLess(report["net_forward_force_at_vertical_support_n"], 3900.0)
        self.assertFalse(report["unsupported_vertical_equilibrium_valid"])

    def test_seat_proof_load_is_supportable_but_support_remains_serialized(self) -> None:
        report = anchor_geometry_report(self.scenario)
        self.assertGreater(report["seat_proof_forward_force_n"], 500.0)
        self.assertTrue(self.nominal.snapshot["support"]["active"])
        self.assertFalse(self.nominal.snapshot["support"]["release_authorized"])
        self.assertIn("braced_test_fixture", self.nominal.snapshot["support"]["physical_interpretation"])
        self.assertGreater(math.sqrt(sum(v * v for v in self.nominal.snapshot["support"]["torque_on_lower_n_m"])), 200.0)

    def test_snapshot_contains_body_projectile_cable_drive_battery_and_controller(self) -> None:
        snapshot = self.nominal.snapshot
        self.assertEqual(len(snapshot["body"]["full_state_26"]), 26)
        for side in ("left", "right"):
            row = snapshot["sides"][side]
            self.assertIn("projectile", row)
            self.assertIn("harness", row)
            self.assertIn("cable", row)
            self.assertIn("output", row)
            self.assertIn("integral_a", row["drive_axis"])
            self.assertIn("motor_temperature_deg_c", row["drive_axis"])
        self.assertIn("soc", snapshot["battery"])
        self.assertIn("proof_hold_accumulator_s", snapshot["supervisor"])

    def test_snapshot_json_roundtrip_and_zero_duration_i2_are_exact(self) -> None:
        roundtrip = json.loads(json.dumps(self.nominal.snapshot, allow_nan=False))
        validate_i2_snapshot(self.scenario, roundtrip)
        imported = initialize_i2_zero_duration(self.scenario, roundtrip)
        self.assertEqual(snapshot_differences(roundtrip, imported), [])
        runtime = load_i2_runtime_state(self.scenario, roundtrip)
        self.assertEqual(len(runtime.body_state_26), 26)
        self.assertEqual(set(runtime.projectiles), {"left", "right"})

    def test_i2_export_is_derived_from_explicit_runtime_not_a_snapshot_template(self) -> None:
        runtime = load_i2_runtime_state(self.scenario, self.nominal.snapshot)
        runtime.time_s += 0.001
        runtime.projectiles["left"].peak_contact_n += 1.0
        runtime.projectiles["left"].brake_work_j += 0.25
        exported = export_i2_zero_duration(self.scenario, runtime)
        self.assertAlmostEqual(exported["time_s"], self.nominal.snapshot["time_s"] + 0.001)
        self.assertAlmostEqual(
            exported["sides"]["left"]["receiver"]["peak_normal_contact_force_n"],
            self.nominal.snapshot["sides"]["left"]["receiver"]["peak_normal_contact_force_n"] + 1.0,
        )
        self.assertAlmostEqual(
            exported["sides"]["left"]["output"]["catch_brake_work_j"],
            self.nominal.snapshot["sides"]["left"]["output"]["catch_brake_work_j"] + 0.25,
        )

    def test_any_tampered_continuity_field_is_rejected(self) -> None:
        mutations = (
            ("paid length", lambda x: x["sides"]["left"]["cable"].__setitem__("paid_unstretched_length_m", x["sides"]["left"]["cable"]["paid_unstretched_length_m"] + 0.001)),
            ("body pose", lambda x: x["body"]["full_state_26"].__setitem__(0, x["body"]["full_state_26"][0] + 0.001)),
            ("battery SOC", lambda x: x["battery"].__setitem__("soc", x["battery"]["soc"] - 0.001)),
            ("controller timer", lambda x: x["supervisor"].__setitem__("proof_hold_accumulator_s", 0.0)),
            ("clutch", lambda x: x["sides"]["right"]["drive_axis"].__setitem__("clutch_locked", False)),
        )
        for label, mutate in mutations:
            with self.subTest(label=label):
                changed = deepcopy(self.nominal.snapshot)
                mutate(changed)
                _resign(changed)
                with self.assertRaises(AnchorA5BError):
                    validate_i2_snapshot(self.scenario, changed)

    def test_resigned_semantic_tampering_is_rejected(self) -> None:
        mutations = (
            ("hardware predictive", lambda x: x.__setitem__("hardware_predictive", True)),
            ("coordinate axes", lambda x: x["coordinate_system"]["axes"].__setitem__("z", "backward")),
            ("scenario id", lambda x: x["provenance"].__setitem__("scenario_id", "other")),
            ("case", lambda x: x["provenance"].__setitem__("case", "right_keeper_disabled")),
            ("keeper", lambda x: x["sides"]["left"]["receiver"].__setitem__("keeper_closed", False)),
            ("receiver force", lambda x: x["sides"]["left"]["receiver"].__setitem__("keeper_force_n", 0.0)),
            ("support torque", lambda x: x["support"]["torque_on_lower_n_m"].__setitem__(0, 0.0)),
            ("support interpretation", lambda x: x["support"].__setitem__("physical_interpretation", "validated_feet")),
            ("supervisor", lambda x: x["supervisor"].__setitem__("state", "LIFT_AUTHORIZED")),
            ("derived COM", lambda x: x["body"]["whole_com_m"].__setitem__(0, x["body"]["whole_com_m"][0] + 0.1)),
            ("battery bus", lambda x: x["battery"].__setitem__("bus_voltage_v", x["battery"]["bus_voltage_v"] + 1.0)),
            ("limiter", lambda x: x["sides"]["right"]["drive_axis"].__setitem__("limiter_tripped", True)),
            ("proof filter", lambda x: x["supervisor"]["sampled_tension_rate_n_per_s"].__setitem__("left", 100.0)),
            ("raw proof rate", lambda x: x["supervisor"]["raw_sampled_tension_rate_n_per_s"].__setitem__("left", 100.0)),
            ("drive command", lambda x: x["sides"]["right"]["drive_axis"].__setitem__("command_speed_m_per_s", 0.01)),
            ("drive integral", lambda x: x["sides"]["right"]["drive_axis"].__setitem__("integral_a", 1.0)),
            ("retrieved length", lambda x: x["sides"]["right"]["drive_axis"].__setitem__("retrieved_m", x["sides"]["right"]["drive_axis"]["retrieved_m"] + 0.01)),
            ("projectile spin", lambda x: x["sides"]["left"]["projectile"]["omega_rad_per_s"].__setitem__(0, 10.0)),
            ("momentum residual", lambda x: x["ledgers"]["global_linear_momentum_residual_n_s"].__setitem__(0, x["ledgers"]["global_linear_momentum_residual_n_s"][0] + 1.0)),
            ("holding brake", lambda x: x["sides"]["right"]["output"].__setitem__("holding_brake_fraction", 0.0)),
        )
        for label, mutate in mutations:
            with self.subTest(label=label):
                changed = deepcopy(self.nominal.snapshot)
                mutate(changed)
                _resign(changed)
                with self.assertRaises(AnchorA5BError):
                    validate_i2_snapshot(self.scenario, changed)

    def test_keeper_catch_brake_clutch_and_support_faults_block_handoff(self) -> None:
        for name, result in self.faults.items():
            with self.subTest(case=name):
                self.assertFalse(result.summary["ready_for_i2_snapshot"])
                self.assertIsNone(result.snapshot)

    def test_catch_brake_failure_is_explicit_not_a_timeout(self) -> None:
        result = self.faults["right_catch_brake_failed"]
        self.assertEqual(result.summary["terminal_state"], "FAULT_BLOCKED_I2")
        self.assertIn("CATCH_BRAKE", result.summary["fault_code"])

    def test_finite_tether_end_is_detected_without_silent_length_clamp(self) -> None:
        result = self.faults["right_tether_end_at_5m"]
        self.assertEqual(result.summary["terminal_state"], "FAULT_BLOCKED_I2")
        self.assertEqual(result.summary["fault_code"], "RIGHT_TETHER_END_STOP")

    def test_proof_cannot_pass_with_open_clutch(self) -> None:
        result = self.faults["right_clutch_open"]
        self.assertIn("CLUTCH", result.summary["fault_code"])
        self.assertFalse(result.summary["operational_seat_proof_passed"])

    def test_proof_was_generated_by_nonzero_drive_current(self) -> None:
        for side in ("left", "right"):
            axis = self.nominal.snapshot["sides"][side]["drive_axis"]
            self.assertTrue(axis["clutch_locked"])
            self.assertGreater(axis["motor_loss_j"], 0.0)
            self.assertGreater(axis["retrieved_m"], 0.15)
            self.assertLess(abs(axis["phase_current_a"]), 0.1)
            self.assertEqual(self.nominal.snapshot["sides"][side]["output"]["holding_brake_fraction"], 1.0)

    def test_all_serialized_quaternions_are_normalized(self) -> None:
        snapshot = self.nominal.snapshot
        quaternions = [snapshot["body"]["lower"]["q"], snapshot["body"]["upper"]["q"]]
        quaternions.extend(snapshot["sides"][side]["projectile"]["q"] for side in ("left", "right"))
        for quaternion in quaternions:
            self.assertLess(abs(sum(v * v for v in quaternion) - 1.0), 1e-10)

    def test_constrained_launch_impulse_has_no_joint_velocity_jump(self) -> None:
        y = body3d.initial_state(self.scenario.body, self.scenario.body_case)
        kin = body3d._kinematics(self.scenario.body, y)
        point = body3d.add(kin["pu"], (-0.25, -0.2925, 0.0))
        updated = body3d.apply_segment_impulses(
            self.scenario.body, y, upper_impulses=((point, (0.0, 0.0, -7.0)),),
        )
        after = body3d._kinematics(self.scenario.body, updated)
        self.assertLess(body3d.norm(body3d.sub(after["vjl"], after["vju"])), 1e-12)


if __name__ == "__main__":
    unittest.main()
