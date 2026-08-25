from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest


SIMULATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIMULATION_ROOT / "src"))

from odm_sim.stage01 import (  # noqa: E402
    ScenarioCase,
    ScenarioError,
    analytic_state,
    evaluate_acceptance,
    load_scenario,
    run_convergence,
    simulate_case,
)
from odm_sim.svg_plot import write_stage01_svg  # noqa: E402


class Stage01Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario_path = (
            SIMULATION_ROOT / "scenarios" / "stage_01_toy_1d.json"
        )
        cls.scenario = load_scenario(cls.scenario_path)

    def test_scenario_is_valid_json_and_approved(self) -> None:
        raw = json.loads(self.scenario_path.read_text(encoding="utf-8"))
        self.assertEqual(raw["stage_0_status"], "approved")
        self.assertFalse(raw["hardware_predictive"])

    def test_primary_endpoint_matches_hand_solution(self) -> None:
        result = simulate_case(self.scenario, "primary_constant_tension", 0.01)
        endpoint = result.endpoint
        self.assertAlmostEqual(endpoint.acceleration_m_per_s2, 2.19335, places=12)
        self.assertAlmostEqual(endpoint.velocity_m_per_s, 4.38670, places=12)
        self.assertAlmostEqual(endpoint.position_m, 4.38670, places=12)
        self.assertAlmostEqual(endpoint.kinetic_energy_j, 96.21568445, places=10)
        self.assertAlmostEqual(endpoint.potential_energy_j, 430.18831555, places=10)
        self.assertAlmostEqual(endpoint.cable_work_j, 526.404, places=10)

    def test_configured_endpoint_matches_derived_analytic_endpoint(self) -> None:
        for case in self.scenario.cases.values():
            position, velocity, acceleration, cable_work = analytic_state(
                self.scenario, case, self.scenario.duration_s
            )
            configured = case.configured_analytic_endpoint
            if "position" in configured:
                self.assertAlmostEqual(position, configured["position"], places=12)
            if "velocity" in configured:
                self.assertAlmostEqual(velocity, configured["velocity"], places=12)
            if "acceleration" in configured:
                self.assertAlmostEqual(
                    acceleration, configured["acceleration"], places=12
                )
            if "cable_work" in configured:
                self.assertAlmostEqual(cable_work, configured["cable_work"], places=10)

    def test_equilibrium_does_not_drift(self) -> None:
        result = simulate_case(self.scenario, "equilibrium", 0.01)
        self.assertLessEqual(
            abs(result.endpoint.position_m),
            float(self.scenario.acceptance["equilibrium_position_max"]),
        )
        self.assertLessEqual(
            abs(result.endpoint.velocity_m_per_s),
            float(self.scenario.acceptance["equilibrium_velocity_max"]),
        )
        self.assertLessEqual(abs(result.endpoint.acceleration_m_per_s2), 1.0e-14)

    def test_energy_balance(self) -> None:
        result = simulate_case(self.scenario, "primary_constant_tension", 0.01)
        self.assertLessEqual(
            max(abs(row.energy_residual_j) for row in result.samples), 1.0e-10
        )
        self.assertLessEqual(
            max(row.normalized_energy_residual for row in result.samples), 1.0e-12
        )

    def test_negative_tension_is_rejected(self) -> None:
        with self.assertRaisesRegex(ScenarioError, "negative tension"):
            ScenarioCase("invalid", -0.001, {})

    def test_time_step_must_divide_duration(self) -> None:
        with self.assertRaisesRegex(ScenarioError, "divide"):
            simulate_case(self.scenario, "primary_constant_tension", 0.03)

    def test_convergence_and_all_acceptance_checks(self) -> None:
        primary = simulate_case(self.scenario, "primary_constant_tension", 0.01)
        equilibrium = simulate_case(self.scenario, "equilibrium", 0.01)
        convergence = run_convergence(self.scenario, "primary_constant_tension")
        acceptance = evaluate_acceptance(
            self.scenario, primary, equilibrium, convergence
        )
        self.assertTrue(acceptance["passed"], acceptance)
        self.assertTrue(all(acceptance["checks"].values()))

    def test_svg_contains_units_and_all_panels(self) -> None:
        result = simulate_case(self.scenario, "primary_constant_tension", 0.01)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "plot.svg"
            write_stage01_svg(result, path)
            svg = path.read_text(encoding="utf-8")
        for required in (
            "Position y (m)",
            "Velocity v (m/s)",
            "Acceleration a (m/s²)",
            "Force (N)",
            "Energy/work (J)",
            "Wcable − ΔEmech (J)",
        ):
            self.assertIn(required, svg)


if __name__ == "__main__":
    unittest.main()
