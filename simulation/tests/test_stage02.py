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

from odm_sim.stage02 import (  # noqa: E402
    Stage02Error,
    evaluate_stage02_acceptance,
    force_speed_point,
    force_speed_sweep,
    load_stage02_scenario,
    run_stage02_convergence,
    simulate_stage02,
    stage01_reduction,
)
from odm_sim.stage02_plot import (  # noqa: E402
    write_stage02_time_history_svg,
    write_stage02_tradeoff_svg,
)


class Stage02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario_path = (
            SIMULATION_ROOT / "scenarios" / "stage_02_ideal_winch.json"
        )
        cls.scenario = load_stage02_scenario(cls.scenario_path)

    def test_scenario_is_non_predictive_and_stage_1_is_approved(self) -> None:
        raw = json.loads(self.scenario_path.read_text(encoding="utf-8"))
        self.assertEqual(raw["stage_1_status"], "approved")
        self.assertFalse(raw["hardware_predictive"])
        self.assertEqual(raw["model"]["power_flow_mode"], "motoring_only")
        self.assertIn("backdriving", raw["model"]["excluded"])
        self.assertIn("regeneration", raw["model"]["excluded"])

    def test_reference_force_effective_mass_and_acceleration_by_hand(self) -> None:
        p = self.scenario.parameters
        self.assertAlmostEqual(p.drive_force_n, 122.4, places=12)
        self.assertAlmostEqual(p.reflected_rotating_mass_kg, 1.544, places=12)
        self.assertAlmostEqual(p.effective_mass_kg, 11.544, places=12)
        self.assertAlmostEqual(
            p.acceleration_m_per_s2, 2.1078915453915443, places=14
        )

    def test_primary_endpoint_matches_constant_acceleration_solution(self) -> None:
        endpoint = simulate_stage02(self.scenario, 0.01).endpoint
        self.assertAlmostEqual(endpoint.position_m, 4.215783090783089, places=12)
        self.assertAlmostEqual(
            endpoint.velocity_m_per_s, 4.215783090783089, places=12
        )
        self.assertAlmostEqual(
            endpoint.motor_speed_rpm, 4830.931568889771, places=9
        )

    def test_payload_cable_tension_is_not_total_drum_drive_force(self) -> None:
        endpoint = simulate_stage02(self.scenario, 0.01).endpoint
        self.assertAlmostEqual(endpoint.payload_line_tension_n, 119.14541545391543)
        self.assertGreater(
            endpoint.static_drive_force_n, endpoint.payload_line_tension_n
        )
        rotational_acceleration_force = (
            self.scenario.parameters.reflected_rotating_mass_kg
            * endpoint.acceleration_m_per_s2
        )
        self.assertAlmostEqual(
            endpoint.static_drive_force_n - endpoint.payload_line_tension_n,
            rotational_acceleration_force,
            places=12,
        )
        drum_acceleration_force = (
            self.scenario.parameters.drum_inertia_kg_m2
            / self.scenario.parameters.drum_radius_m**2
            * endpoint.acceleration_m_per_s2
        )
        self.assertAlmostEqual(
            endpoint.gearbox_output_force_n - endpoint.payload_line_tension_n,
            drum_acceleration_force,
            places=12,
        )

    def test_energy_and_declared_loss_close(self) -> None:
        result = simulate_stage02(self.scenario, 0.01)
        endpoint = result.endpoint
        self.assertAlmostEqual(endpoint.motor_input_work_j, 607.0727650727658)
        self.assertAlmostEqual(endpoint.gearbox_loss_j, 89.14144943751334)
        self.assertAlmostEqual(
            endpoint.mechanical_energy_change_j, 517.9313156352524, places=10
        )
        self.assertLessEqual(
            max(abs(row.energy_residual_j) for row in result.samples), 1.0e-10
        )

    def test_motor_rotor_and_gearbox_power_split(self) -> None:
        endpoint = simulate_stage02(self.scenario, 0.01).endpoint
        p = self.scenario.parameters
        rotor_energy_rate = (
            p.motor_inertia_kg_m2
            * endpoint.motor_speed_rad_per_s
            * p.motor_angular_acceleration_rad_per_s2
        )
        self.assertAlmostEqual(
            endpoint.motor_input_power_w,
            rotor_energy_rate + endpoint.gearbox_input_power_w,
            places=11,
        )
        self.assertAlmostEqual(
            endpoint.gearbox_output_power_w,
            p.gearbox_efficiency * endpoint.gearbox_input_power_w,
            places=11,
        )

    def test_force_speed_and_power_identity(self) -> None:
        point = force_speed_point(self.scenario.parameters)
        omega = 6500.0 * 2.0 * math.pi / 60.0
        self.assertAlmostEqual(point["drive_force_n"], 122.4)
        self.assertAlmostEqual(point["line_speed_m_per_s"], 0.025 * omega / 3.0)
        self.assertAlmostEqual(
            point["output_power_w"], 0.85 * 1.2 * omega, places=11
        )
        self.assertLessEqual(point["relative_power_residual"], 1.0e-14)

    def test_force_speed_tradeoff_with_ratio(self) -> None:
        low = force_speed_point(self.scenario.parameters, gear_ratio=3.0)
        high = force_speed_point(self.scenario.parameters, gear_ratio=20.0)
        self.assertAlmostEqual(high["drive_force_n"] / low["drive_force_n"], 20 / 3)
        self.assertAlmostEqual(
            high["line_speed_m_per_s"] / low["line_speed_m_per_s"], 3 / 20
        )
        self.assertAlmostEqual(high["output_power_w"], low["output_power_w"])

    def test_motor_inertia_reflects_with_ratio_squared(self) -> None:
        p = replace(
            self.scenario.parameters,
            drum_inertia_kg_m2=0.0,
            gear_ratio=3.0,
        )
        high = replace(p, gear_ratio=6.0)
        self.assertAlmostEqual(
            high.reflected_rotating_mass_kg / p.reflected_rotating_mass_kg, 4.0
        )

    def test_stage_1_zero_loss_zero_inertia_reduction(self) -> None:
        reduction = stage01_reduction(self.scenario)
        self.assertAlmostEqual(reduction["drive_force_n"], 120.0)
        self.assertLessEqual(reduction["position_abs_error_m"], 1.0e-12)
        self.assertLessEqual(reduction["velocity_abs_error_m_per_s"], 1.0e-12)
        self.assertLessEqual(
            reduction["acceleration_abs_error_m_per_s2"], 1.0e-12
        )

    def test_invalid_parameters_and_backdrive_case_are_rejected(self) -> None:
        with self.assertRaisesRegex(Stage02Error, "gear ratio"):
            replace(self.scenario.parameters, gear_ratio=0.0)
        with self.assertRaisesRegex(Stage02Error, "drum radius"):
            replace(self.scenario.parameters, drum_radius_m=-0.01)
        with self.assertRaisesRegex(Stage02Error, "efficiency"):
            replace(self.scenario.parameters, gearbox_efficiency=1.1)
        low_force = replace(self.scenario.parameters, gear_ratio=1.0)
        with self.assertRaisesRegex(Stage02Error, "backdrive"):
            simulate_stage02(self.scenario, parameters=low_force)

    def test_convergence_and_all_machine_acceptance_checks(self) -> None:
        result = simulate_stage02(self.scenario, 0.01)
        rows = force_speed_sweep(self.scenario)
        convergence = run_stage02_convergence(self.scenario)
        acceptance = evaluate_stage02_acceptance(
            self.scenario, result, rows, convergence
        )
        self.assertTrue(acceptance["passed"], acceptance)
        self.assertTrue(all(acceptance["checks"].values()))

    def test_svgs_contain_units_and_required_panels(self) -> None:
        result = simulate_stage02(self.scenario, 0.01)
        with tempfile.TemporaryDirectory() as directory:
            history_path = Path(directory) / "history.svg"
            tradeoff_path = Path(directory) / "tradeoff.svg"
            write_stage02_time_history_svg(result, history_path)
            write_stage02_tradeoff_svg(self.scenario, tradeoff_path)
            history = history_path.read_text(encoding="utf-8")
            tradeoff = tradeoff_path.read_text(encoding="utf-8")
        for required in (
            "Position y (m)",
            "Line/body speed (m/s)",
            "Force (N)",
            "Motor speed (rpm)",
            "Energy/work (J)",
        ):
            self.assertIn(required, history)
        for required in (
            "Drive force (N)",
            "Line speed (m/s)",
            "Effective mass (kg)",
            "Available output power (W)",
        ):
            self.assertIn(required, tradeoff)


if __name__ == "__main__":
    unittest.main()
