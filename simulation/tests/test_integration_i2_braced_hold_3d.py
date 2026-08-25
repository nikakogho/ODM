from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import pickle
import unittest

from simulation.src.odm_sim import stage08a_multibody_3d as body3d
from simulation.src.odm_sim.anchor_a5b_continuous_capture_3d import load_i2_runtime_state
from simulation.src.odm_sim.integration_i2_braced_hold_3d import (
    IntegrationI2Error,
    capstan_internal_torque_ledger,
    convergence_check,
    drivetrain_algebraic_fixture,
    evaluate_acceptance,
    initial_interlock_fault,
    load_scenario,
    run_all_cases,
    seal_checkpoint,
)


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "integration_i2_braced_hold_3d.json"


class IntegrationI2BracedHold3DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_scenario(SCENARIO)
        cls.results = run_all_cases(cls.scenario)
        cls.nominal = cls.results["nominal_braced_zero_command_hold"]
        cls.convergence = convergence_check(cls.scenario, cls.nominal)
        cls.acceptance = evaluate_acceptance(
            cls.scenario, cls.results, cls.convergence
        )

    def test_every_declared_acceptance_gate_passes(self) -> None:
        self.assertTrue(all(self.acceptance.values()), self.acceptance)

    def test_exact_a5b_state_is_continued_without_clock_reset(self) -> None:
        summary = self.nominal.summary
        first = self.nominal.samples[0]
        self.assertTrue(summary["input_snapshot_field_exact"])
        self.assertEqual(first["elapsed_i2_s"], 0.0)
        self.assertEqual(
            first["absolute_time_s"], self.scenario.input_snapshot["time_s"]
        )
        self.assertAlmostEqual(
            self.nominal.samples[-1]["absolute_time_s"],
            self.scenario.input_snapshot["time_s"] + self.scenario.duration_s,
            places=10,
        )

    def test_nominal_is_a_real_two_second_locked_continuation(self) -> None:
        row = self.nominal.summary
        self.assertEqual(row["terminal_state"], "I2_1_BRACED_HOLD_COMPLETE")
        self.assertEqual(row["fault_code"], "NONE")
        self.assertAlmostEqual(row["elapsed_time_s"], 2.0, places=10)
        self.assertGreater(row["rhs_evaluations"], 0)
        self.assertTrue(row["support_active_throughout"])
        self.assertTrue(row["holding_brakes_active_throughout"])
        self.assertTrue(row["motion_command_was_zero"])
        self.assertTrue(row["all_receivers_seated_throughout"])
        self.assertEqual(row["maximum_axis_speed_rad_per_s"], 0.0)
        self.assertEqual(row["maximum_axis_displacement_rad"], 0.0)
        self.assertEqual(row["maximum_paid_length_change_m"], 0.0)

    def test_full_a5b_stationarity_and_receiver_gates_remain_true(self) -> None:
        row = self.nominal.summary
        gates = self.scenario.gates
        self.assertLessEqual(
            row["maximum_body_com_excursion_m"],
            gates["maximum_body_com_excursion_m"],
        )
        self.assertLessEqual(
            row["maximum_projectile_position_excursion_m"],
            gates["maximum_projectile_position_excursion_m"],
        )
        self.assertLessEqual(
            row["maximum_tension_span_n"], gates["maximum_tension_span_n"]
        )
        self.assertLessEqual(
            row["maximum_contact_force_n"], self.scenario.a5b.impact_capacity_n
        )
        self.assertLessEqual(
            row["maximum_keeper_force_n"], self.scenario.a5b.keeper_capacity_n
        )
        self.assertGreaterEqual(
            row["minimum_receiver_stop_margin_rad"],
            gates["minimum_receiver_stop_margin_rad"],
        )

    def test_provisional_braced_fixture_has_margin_and_never_saturates(self) -> None:
        row = self.nominal.summary
        self.assertFalse(row["support_saturated_ever"])
        self.assertLessEqual(row["maximum_support_horizontal_utilization"], 0.8)
        self.assertLessEqual(row["maximum_support_moment_utilization"], 0.8)

    def test_force_moment_momentum_and_energy_ledgers_close(self) -> None:
        row = self.nominal.summary
        gates = self.scenario.gates
        checks = {
            "step force": (
                row["maximum_step_force_residual_n"],
                gates["maximum_step_force_residual_n"],
            ),
            "step moment": (
                row["maximum_step_moment_residual_n_m"],
                gates["maximum_step_moment_residual_n_m"],
            ),
            "linear momentum": (
                row["maximum_sampled_physical_body_projectile_linear_momentum_residual_n_s"],
                gates["maximum_linear_momentum_residual_n_s"],
            ),
            "angular momentum": (
                row["maximum_sampled_physical_body_projectile_angular_momentum_residual_n_m_s"],
                gates["maximum_angular_momentum_residual_n_m_s"],
            ),
            "mechanical energy": (
                row["maximum_sampled_mechanical_energy_residual_j"],
                gates["maximum_mechanical_energy_residual_j"],
            ),
        }
        for label, (actual, limit) in checks.items():
            with self.subTest(label=label):
                self.assertLessEqual(actual, limit)

    def test_electrical_and_thermal_ledgers_close_while_idle_loads_evolve(self) -> None:
        row = self.nominal.summary
        gates = self.scenario.gates
        self.assertLessEqual(
            row["maximum_electrical_power_residual_w"],
            gates["maximum_electrical_power_residual_w"],
        )
        self.assertLessEqual(
            abs(row["battery_energy_residual_j"]),
            gates["maximum_integrated_electrical_residual_j"],
        )
        self.assertLessEqual(
            row["maximum_thermal_energy_residual_j"],
            gates["maximum_thermal_energy_residual_j"],
        )
        initial_soc = self.scenario.input_snapshot["battery"]["soc"]
        initial_esc = self.scenario.input_snapshot["sides"]["left"]["drive_axis"][
            "esc_temperature_deg_c"
        ]
        self.assertLess(row["final_battery_soc"], initial_soc)
        self.assertGreater(row["final_left_esc_temperature_deg_c"], initial_esc)

    def test_cable_topology_transport_and_endpoint_reactions_close(self) -> None:
        row = self.nominal.summary
        gate = self.scenario.gates["maximum_cable_length_closure_residual_m"]
        self.assertLessEqual(row["maximum_cable_total_length_residual_m"], gate)
        self.assertLessEqual(row["maximum_cable_clutch_transport_residual_m"], gate)
        self.assertLessEqual(row["maximum_cable_rotor_transport_residual_m"], gate)
        self.assertLessEqual(
            row["maximum_internal_line_force_residual_n"],
            self.scenario.gates["maximum_internal_line_force_residual_n"],
        )
        self.assertLessEqual(
            row["maximum_internal_line_moment_residual_n_m"],
            self.scenario.gates["maximum_internal_line_moment_residual_n_m"],
        )

    def test_faults_block_and_initial_support_fault_advances_nothing(self) -> None:
        for name, result in self.results.items():
            if name == "nominal_braced_zero_command_hold":
                continue
            with self.subTest(case=name):
                self.assertEqual(result.summary["terminal_state"], "FAULT_BLOCKED_I2_1")
                self.assertNotEqual(result.summary["fault_code"], "NONE")
                self.assertIsNone(result.checkpoint)
        initial = self.results["support_feedback_open_at_start"]
        self.assertEqual(initial.summary["rhs_evaluations"], 0)
        self.assertEqual(initial.summary["elapsed_time_s"], 0.0)
        self.assertEqual(
            initial.samples[0]["absolute_time_s"],
            self.scenario.input_snapshot["time_s"],
        )
        live = self.results["support_feedback_lost_mid_hold"]
        self.assertEqual(live.summary["fault_code"], "SUPPORT_FEEDBACK_LOST")
        self.assertAlmostEqual(live.summary["elapsed_time_s"], 0.75, places=10)
        self.assertEqual(
            live.summary["rhs_evaluations"],
            4 * round(0.75 / self.scenario.physics_dt_s),
        )

    def test_initial_interlock_checks_are_read_only_and_cover_state_classes(self) -> None:
        base_case = self.scenario.cases[0]
        mutations = (
            ("brake", "HOLDING_BRAKE_INTERLOCK_OPEN", lambda x: setattr(x, "holding_brake_applied", False)),
            ("clutch", "LEFT_CLUTCH_INTERLOCK_OPEN", lambda x: setattr(x.axes["left"], "clutch_locked", False)),
            ("axis", "LEFT_ZERO_MOTION_STATE_INVALID", lambda x: setattr(x.axes["left"], "omega_rad_per_s", 0.01)),
            ("keeper", "LEFT_RECEIVER_INTERLOCK_OPEN", lambda x: setattr(x.projectiles["left"], "keeper_closed", False)),
            ("transport", "LEFT_ROTOR_CABLE_TRANSPORT_MISMATCH", lambda x: setattr(x.projectiles["left"], "output_angle_rad", x.projectiles["left"].output_angle_rad + 0.1)),
        )
        for label, expected, mutate in mutations:
            with self.subTest(label=label):
                state = load_i2_runtime_state(
                    self.scenario.a5b, deepcopy(self.scenario.input_snapshot)
                )
                mutate(state)
                before = pickle.dumps(state)
                self.assertEqual(
                    initial_interlock_fault(self.scenario, base_case, state), expected
                )
                self.assertEqual(pickle.dumps(state), before)

    def test_nonzero_capstan_geometry_and_internal_torque_algebra(self) -> None:
        fixture = drivetrain_algebraic_fixture(self.scenario)
        for label, residual in fixture.items():
            with self.subTest(label=label):
                self.assertLessEqual(residual, 1e-10)
        radius = self.scenario.a5b.capstan_radius_m
        row = capstan_internal_torque_ledger(
            high_tension_n=303.4,
            tail_tension_n=40.0,
            radius_m=radius,
            drive_torque_n_m=1.2,
            brake_torque_n_m=-6.7,
            relative_speed_rad_per_s=2.75,
        )
        self.assertAlmostEqual(row["load_torque_n_m"], (303.4 - 40.0) * radius)
        with self.assertRaises(IntegrationI2Error):
            capstan_internal_torque_ledger(
                high_tension_n=20.0,
                tail_tension_n=40.0,
                radius_m=radius,
                drive_torque_n_m=0.0,
                brake_torque_n_m=0.0,
                relative_speed_rad_per_s=0.0,
            )
        housing_rate = -0.3
        rotor_rate = housing_rate + 2.75
        rotor_line_torque = -row["load_torque_n_m"]
        housing_line_torque = row["load_torque_n_m"]
        pair_power = rotor_line_torque * rotor_rate + housing_line_torque * housing_rate
        self.assertAlmostEqual(pair_power, rotor_line_torque * 2.75)

    def test_checkpoint_is_self_consistent_and_still_forbids_motion(self) -> None:
        candidate = deepcopy(self.nominal.checkpoint)
        self.assertIsNotNone(candidate)
        digest = candidate.pop("integrity_sha256")
        encoded = json.dumps(
            candidate, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), digest)
        self.assertEqual(candidate["status"], "I2_1_BRACED_HOLD_CANDIDATE")
        self.assertFalse(candidate["acceptance_evaluated"])
        self.assertFalse(candidate["motion_authorized"])
        self.assertFalse(candidate["support_release_authorized"])
        self.assertEqual(len(candidate["runtime"]["body_state_26"]), 26)
        self.assertEqual(set(candidate["runtime"]["projectiles"]), {"left", "right"})
        self.assertFalse(
            candidate["model_boundaries"]["drivetrain_physical_angular_momentum_modeled"]
        )
        sealed = seal_checkpoint(self.nominal.checkpoint, self.acceptance)
        self.assertIsNotNone(sealed)
        self.assertEqual(sealed["status"], "I2_1_BRACED_HOLD_PASSED")
        self.assertTrue(sealed["acceptance_evaluated"])
        self.assertTrue(all(sealed["acceptance"].values()))

    def test_failed_gate_cannot_produce_a_passing_checkpoint(self) -> None:
        impossible = deepcopy(self.scenario)
        impossible.gates["maximum_body_com_excursion_m"] = -1.0
        acceptance = evaluate_acceptance(impossible, self.results, self.convergence)
        self.assertFalse(
            acceptance["body_projectiles_tension_and_transport_remain_stationary"]
        )
        self.assertIsNone(seal_checkpoint(self.nominal.checkpoint, acceptance))

    def test_half_step_refinement_is_below_every_declared_limit(self) -> None:
        self.assertTrue(self.convergence["fine_terminal_is_complete"])
        self.assertTrue(self.convergence["fine_all_nominal_physics_gates_pass"])
        self.assertTrue(all(self.convergence["fine_nominal_gate_checks"].values()))
        self.assertTrue(
            self.convergence["residuals_refine_or_are_below_numerical_floor"]
        )
        gates = self.scenario.gates
        limits = {
            "final_com_difference_m": "maximum_half_step_final_com_difference_m",
            "final_tension_difference_n": "maximum_half_step_final_tension_difference_n",
            "final_projectile_position_difference_m": "maximum_half_step_projectile_position_difference_m",
            "final_projectile_attitude_difference_rad": "maximum_half_step_projectile_attitude_difference_rad",
            "final_soc_difference": "maximum_half_step_soc_difference",
            "final_temperature_difference_deg_c": "maximum_half_step_temperature_difference_deg_c",
            "linear_momentum_residual_difference_n_s": "maximum_half_step_momentum_residual_difference_n_s",
            "angular_momentum_residual_difference_n_m_s": "maximum_half_step_angular_momentum_residual_difference_n_m_s",
            "energy_residual_difference_j": "maximum_half_step_energy_residual_difference_j",
        }
        for metric, gate in limits.items():
            with self.subTest(metric=metric):
                self.assertLessEqual(self.convergence[metric], gates[gate])

    def test_mounts_are_mirror_symmetric_with_axial_vector_semantics(self) -> None:
        left = self.scenario.left_mount_point_upper_local_m
        right = self.scenario.right_mount_point_upper_local_m
        self.assertEqual(right, (-left[0], left[1], left[2]))
        left_axis = self.scenario.left_shaft_axis_upper_local
        right_axis = self.scenario.right_shaft_axis_upper_local
        self.assertEqual(right_axis, (left_axis[0], -left_axis[1], -left_axis[2]))
        self.assertAlmostEqual(body3d.dot(left_axis, self.scenario.left_retrieval_radial_upper_local), 0.0)
        self.assertAlmostEqual(body3d.dot(right_axis, self.scenario.right_retrieval_radial_upper_local), 0.0)


if __name__ == "__main__":
    unittest.main()
