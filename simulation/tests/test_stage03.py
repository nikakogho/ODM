from __future__ import annotations

from dataclasses import replace
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage03 import (  # noqa: E402
    Stage03Error,
    evaluate_stage03_acceptance,
    load_stage03_scenario,
    no_load_fit,
    run_envelope_sweep,
    run_stage03_convergence,
    simulate_stage03,
    stage02_steady_reduction,
    static_hold_current_a,
    validate_motor_curve,
)
from odm_sim.stage03_plot import (  # noqa: E402
    write_stage03_envelope_svg,
    write_stage03_time_history_svg,
)


class Stage03Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.path = SIMULATION_ROOT / "scenarios" / "stage_03_electrical_1d.json"
        cls.scenario = load_stage03_scenario(cls.path)
        cls.primary = simulate_stage03(cls.scenario, "primary_stage_2_torque")
        cls.voltage_case = simulate_stage03(cls.scenario, "voltage_ceiling")

    def test_scope_is_non_predictive_positive_motoring_only(self) -> None:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertFalse(raw["hardware_predictive"])
        self.assertEqual(raw["stage_2_status"], "approved")
        self.assertEqual(raw["model_domain"]["power_flow"], "positive_motoring_only")
        self.assertIn("negative_torque_and_regeneration", raw["model_domain"]["excluded"])

    def test_static_hold_current_balances_gravity(self) -> None:
        current = static_hold_current_a(self.scenario)
        torque = self.scenario.motor.torque_from_current(current)
        force = (
            self.scenario.mechanics.gearbox_efficiency
            * self.scenario.mechanics.gear_ratio
            * torque
            / self.scenario.mechanics.drum_radius_m
        )
        self.assertAlmostEqual(force, 10.0 * 9.80665, places=11)

    def test_manufacturer_no_load_and_curve_points_are_reproduced(self) -> None:
        self.assertEqual(no_load_fit(self.scenario)["absolute_error_rpm"], 0.0)
        rows = validate_motor_curve(self.scenario)
        self.assertLess(max(float(row["torque_relative_error"]) for row in rows), 0.001)
        self.assertLess(max(float(row["output_power_relative_error"]) for row in rows), 0.001)
        self.assertLess(max(float(row["efficiency_abs_error"]) for row in rows), 0.002)
        self.assertFalse(next(row for row in rows if row["point"] == "maximum_output")["allowed_operating_point"])

    def test_stage_2_steady_mapping_is_preserved(self) -> None:
        reduction = stage02_steady_reduction(self.scenario)
        self.assertEqual(reduction["absolute_error_m_per_s2"], 0.0)

    def test_primary_endpoint_and_no_saturation(self) -> None:
        endpoint = self.primary.endpoint
        self.assertAlmostEqual(endpoint.position_m, 4.194756872617742, places=10)
        self.assertAlmostEqual(endpoint.velocity_m_per_s, 4.205243633056016, places=10)
        self.assertAlmostEqual(endpoint.motor_torque_n_m, 1.2, places=12)
        self.assertFalse(any(row.current_limited or row.voltage_limited or row.battery_current_limited for row in self.primary.samples))

    def test_voltage_case_reaches_voltage_ceiling(self) -> None:
        first = next(row for row in self.voltage_case.samples if row.voltage_limited)
        self.assertAlmostEqual(first.time_s, 2.377, places=3)
        self.assertLess(self.voltage_case.endpoint.motor_torque_n_m, 1.2)
        self.assertLess(abs(self.voltage_case.endpoint.acceleration_m_per_s2), 0.001)

    def test_all_declared_limits_are_respected(self) -> None:
        self.assertLessEqual(max(row.motor_current_a for row in self.voltage_case.samples), 100.0 + 1e-8)
        self.assertLessEqual(max(row.battery_current_a for row in self.voltage_case.samples), 80.0 + 1e-8)
        self.assertGreaterEqual(min(row.bus_voltage_v for row in self.voltage_case.samples), self.scenario.esc.min_bus_voltage_v)

    def test_energy_ledger_closes(self) -> None:
        for result in (self.primary, self.voltage_case):
            self.assertLessEqual(max(row.normalized_energy_residual for row in result.samples), 1.0e-7)
            endpoint = result.endpoint
            losses = endpoint.battery_internal_loss_j + endpoint.esc_loss_j + endpoint.motor_internal_loss_j + endpoint.gearbox_loss_j
            self.assertAlmostEqual(endpoint.battery_chemical_energy_j, losses + endpoint.total_stored_energy_change_j, places=5)

    def test_steady_envelope_exposes_limiter_transition(self) -> None:
        rows = run_envelope_sweep(self.scenario)
        self.assertEqual(rows[0]["limiter"], "motor_or_esc_current")
        self.assertIn("bus_voltage", {row["limiter"] for row in rows})
        forces = [float(row["static_line_force_n"]) for row in rows]
        self.assertTrue(all(a >= b - 1e-8 for a, b in zip(forces, forces[1:])))

    def test_convergence_is_far_inside_threshold(self) -> None:
        rows = run_stage03_convergence(self.scenario)
        self.assertLess(max(float(row["position_change_from_coarser_m"]) for row in rows[1:]), 2e-5)
        self.assertLess(max(float(row["velocity_change_from_coarser_m_per_s"]) for row in rows[1:]), 2e-5)

    def test_invalid_parameters_and_unsupported_motion_are_rejected(self) -> None:
        with self.assertRaises(Stage03Error):
            replace(self.scenario.motor, inductance_h=0.0)
        with self.assertRaises(Stage03Error):
            replace(self.scenario.esc, efficiency=1.01)
        with self.assertRaises(Stage03Error):
            replace(self.scenario.battery, internal_resistance_ohm=-0.1)

    def test_machine_acceptance_passes_but_hardware_gate_does_not(self) -> None:
        curves = validate_motor_curve(self.scenario)
        convergence = run_stage03_convergence(self.scenario)
        result = evaluate_stage03_acceptance(self.scenario, self.primary, self.voltage_case, curves, convergence)
        self.assertTrue(result["passed"], result)
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["hardware_gate_passed"])

    def test_svgs_contain_units_and_limit_panels(self) -> None:
        rows = run_envelope_sweep(self.scenario)
        with tempfile.TemporaryDirectory() as directory:
            history = Path(directory) / "history.svg"
            envelope = Path(directory) / "envelope.svg"
            write_stage03_time_history_svg(self.primary, self.voltage_case, history)
            write_stage03_envelope_svg(rows, envelope)
            history_text = history.read_text(encoding="utf-8")
            envelope_text = envelope.read_text(encoding="utf-8")
        for required in ("Current (A)", "Voltage (V)", "Force (N)", "Energy (J)", "Voltage-ceiling case"):
            self.assertIn(required, history_text)
        for required in ("Motor speed (rpm)", "Available static line force", "Battery current"):
            self.assertIn(required, envelope_text)


if __name__ == "__main__":
    unittest.main()
