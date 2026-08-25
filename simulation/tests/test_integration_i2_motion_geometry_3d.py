from __future__ import annotations

from dataclasses import replace
import math
from pathlib import Path
import unittest

from simulation.src.odm_sim import stage08a_multibody_3d as body3d
from simulation.src.odm_sim.integration_i2_motion_geometry_3d import (
    IntegrationI22AError,
    airborne_residual,
    cable_wrench,
    compare_revised_receivers,
    ground_contact,
    load_scenario,
    receiver_terminations,
    run_comparison,
    structural_brace,
    translated_points,
    wall_contact,
)


ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "scenarios" / "integration_i2_motion_geometry_3d.json"


class IntegrationI22AStaticGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = load_scenario(SCENARIO)
        cls.result = run_comparison(cls.scenario)

    def test_every_declared_acceptance_gate_passes(self) -> None:
        self.assertTrue(all(self.result["acceptance"].values()), self.result["acceptance"])

    def test_stage_cannot_authorize_motion_or_support_release(self) -> None:
        self.assertFalse(self.result["motion_authorized"])
        self.assertFalse(self.result["support_release_authorized"])
        self.assertIn("motor motion command", self.result["forbidden_in_i2_2a"])

    def test_sealed_i2_checkpoint_is_replayed_without_force_reset(self) -> None:
        current = self.result["paths"]["current_braced"]
        self.assertLessEqual(current["checkpoint_support_force_difference_n"], 1e-6)
        self.assertAlmostEqual(
            current["checkpoint_replay"]["maximum_line_tension_n"],
            max(self.scenario.current_tensions_n.values()), places=9,
        )

    def test_current_full_weight_vector_balance_matches_closed_form(self) -> None:
        current = self.result["paths"]["current_braced"]["full_vertical_support"]["wrench"]
        directions = current["directions"]
        expected = self.scenario.mass_kg * self.scenario.gravity_m_per_s2 / (
            directions["left"][1] + directions["right"][1]
        )
        self.assertAlmostEqual(current["maximum_line_tension_n"], expected, places=10)
        self.assertLessEqual(current["force_closure_residual_n"], 1e-12)
        self.assertLessEqual(current["moment_closure_residual_n_m"], 1e-12)

    def test_mirror_forces_cancel_laterally_but_not_forward(self) -> None:
        wrench = self.result["paths"]["current_braced"]["full_vertical_support"]["wrench"]
        self.assertLess(abs(wrench["net_line_force_n"][0]), 1e-8)
        self.assertGreater(wrench["net_line_force_n"][2], 3800.0)

    def test_current_seat_proof_fails_feet_polygon_even_before_friction(self) -> None:
        ground = self.result["paths"]["current_braced"]["seat_proof"]["ground"]
        self.assertLess(ground["friction_utilization"], 0.8)
        self.assertGreater(ground["support_polygon_utilization"], 2.0)
        self.assertFalse(ground["feasible"])

    def test_current_full_weight_is_line_feasible_but_needs_real_brace(self) -> None:
        full = self.result["paths"]["current_braced"]["full_vertical_support"]
        self.assertLess(full["wrench"]["line_capacity_utilization"], 0.8)
        self.assertFalse(full["ground"]["feasible"])
        self.assertTrue(full["brace"]["feasible"])
        self.assertGreater(full["brace"]["required_horizontal_rating_at_load_factor_n"], 5700.0)

    def test_brace_capacity_perturbation_fails_in_expected_direction(self) -> None:
        full = self.result["paths"]["current_braced"]["full_vertical_support"]["wrench"]
        weak = replace(self.scenario, brace_horizontal_capacity_n=4000.0)
        self.assertFalse(structural_brace(weak, full)["feasible"])

    def test_revised_front_wall_sweep_reduces_force_but_not_to_airborne_equilibrium(self) -> None:
        revised = self.result["paths"]["revised_receivers"]
        self.assertGreaterEqual(revised["best_forward_force_reduction_fraction"], 0.90)
        self.assertEqual(revised["airborne_equilibrium_pass_count"], 0)
        self.assertGreater(revised["best_airborne_residual_candidate"]["airborne_moment_residual_n_m"], 1.0)

    def test_receiver_grid_result_is_stable_when_grid_is_coarsened(self) -> None:
        coarse = replace(self.scenario, revised_forward_count=9, revised_height_count=9, fraction_station_count=101)
        result = compare_revised_receivers(coarse)
        fine = self.result["paths"]["revised_receivers"]["best_ground_supported_candidate"]
        candidate = result["best_ground_supported_candidate"]
        self.assertAlmostEqual(candidate["receiver_forward_offset_m"], fine["receiver_forward_offset_m"], places=12)
        self.assertAlmostEqual(candidate["receiver_height_m"], fine["receiver_height_m"], places=12)
        self.assertLessEqual(abs(candidate["maximum_ground_supported_vertical_fraction"] - fine["maximum_ground_supported_vertical_fraction"]), 0.01)

    def test_low_tension_approach_remains_inside_ground_envelope(self) -> None:
        approach = self.result["paths"]["wall_approach"]
        self.assertTrue(approach["approach_all_static_stations_ground_feasible"])
        self.assertLess(approach["maximum_approach_ground_utilization"], 0.8)
        self.assertAlmostEqual(approach["approach"][0]["forward_travel_m"], 0.0)
        self.assertGreater(approach["approach"][-1]["forward_travel_m"], 7.5)

    def test_tripled_approach_tension_is_rejected_at_start(self) -> None:
        terminations = {
            side: body3d.add(self.scenario.current_receiver_centers_m[side], self.scenario.termination_offsets_m[side])
            for side in ("left", "right")
        }
        wrench = cable_wrench(
            self.scenario, fairleads_m=self.scenario.fairleads_m,
            terminations_m=terminations, com_m=self.scenario.com_m,
            tension_each_n=3.0 * self.scenario.approach_tension_n,
        )
        self.assertFalse(ground_contact(self.scenario, wrench, com_m=self.scenario.com_m)["feasible"])

    def test_wall_contact_closes_full_weight_wrench_for_two_metres(self) -> None:
        ascent = self.result["paths"]["wall_approach"]["ascent"]
        self.assertTrue(all(row["wall"]["feasible"] for row in ascent))
        self.assertAlmostEqual(ascent[-1]["rise_m"], 2.0)
        self.assertGreater(ascent[-1]["wall"]["wall_normal_n"], ascent[0]["wall"]["wall_normal_n"])

    def test_wall_contact_rejects_any_remaining_vertical_support_requirement(self) -> None:
        row = self.result["paths"]["wall_approach"]["ascent"][0]
        malformed = dict(row["wrench"])
        malformed["required_support_force_n"] = [0.0, 10.0, malformed["required_support_force_n"][2]]
        self.assertFalse(wall_contact(self.scenario, malformed)["feasible"])

    def test_airborne_limit_becomes_exact_only_for_vertical_lines_through_com_plane(self) -> None:
        fairleads = {
            "left": (-0.16, self.scenario.com_m[1], self.scenario.com_m[2]),
            "right": (0.16, self.scenario.com_m[1], self.scenario.com_m[2]),
        }
        terminations = {
            "left": (-0.16, self.scenario.com_m[1] + 5.0, self.scenario.com_m[2]),
            "right": (0.16, self.scenario.com_m[1] + 5.0, self.scenario.com_m[2]),
        }
        wrench = cable_wrench(
            self.scenario, fairleads_m=fairleads, terminations_m=terminations,
            com_m=self.scenario.com_m, vertical_support_fraction=1.0,
        )
        residual = airborne_residual(wrench)
        self.assertLess(residual["force_n"], 1e-10)
        self.assertLess(residual["moment_n_m"], 1e-10)

    def test_parameter_changes_recompute_geometry_not_cached_answers(self) -> None:
        terminations = receiver_terminations(
            self.scenario, height_m=6.0, forward_z_m=4.0, half_spacing_m=0.75
        )
        original = cable_wrench(
            self.scenario, fairleads_m=self.scenario.fairleads_m,
            terminations_m=terminations, com_m=self.scenario.com_m,
            vertical_support_fraction=1.0,
        )
        delta = (0.0, 0.0, 2.0)
        moved = cable_wrench(
            self.scenario, fairleads_m=translated_points(self.scenario.fairleads_m, delta),
            terminations_m=terminations, com_m=body3d.add(self.scenario.com_m, delta),
            vertical_support_fraction=1.0,
        )
        self.assertLess(moved["net_line_force_n"][2], original["net_line_force_n"][2])

    def test_invalid_tension_input_combinations_are_rejected(self) -> None:
        terminations = receiver_terminations(
            self.scenario, height_m=6.0, forward_z_m=4.0, half_spacing_m=0.75
        )
        with self.assertRaises(IntegrationI22AError):
            cable_wrench(
                self.scenario, fairleads_m=self.scenario.fairleads_m,
                terminations_m=terminations, com_m=self.scenario.com_m,
                tension_each_n=100.0, vertical_support_fraction=0.5,
            )


if __name__ == "__main__":
    unittest.main()
