from __future__ import annotations
from copy import deepcopy
import json
import math
from pathlib import Path
import tempfile
import unittest
from simulation.src.odm_sim import stage11a_environment_structure_contacts as model

ROOT=Path(__file__).resolve().parents[1]; SCENARIO=ROOT/"scenarios"/"stage_11a_environment_structure_contacts.json"; CANONICAL=ROOT/"results"/"stage_11a"/"candidate_environment_structure_contacts"

class Stage11ATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.s=model.load_scenario(SCENARIO); cls.audit,cls.acceptance=model.analyze(cls.s)
    def test_scope_is_reduced_simulation_only(self):
        self.assertFalse(self.s.raw["hardware_predictive"]); self.assertFalse(self.s.raw["motion_authorized"]); self.assertFalse(self.s.raw["support_release_authorized"]); self.assertFalse(self.audit["boundary"]["combined_continuous_integrator"])
    def test_both_checkpoint_integrities_are_fresh(self):
        self.assertEqual(self.s.stage10b_checkpoint["integrity_sha256"],model._integrity(self.s.stage10b_checkpoint)); self.assertEqual(self.s.stage_a6_checkpoint["integrity_sha256"],model._integrity(self.s.stage_a6_checkpoint))
    def test_dependency_histories_are_nonempty_and_complete(self):
        self.assertGreater(len(self.s.motion_history),500); self.assertGreater(len(self.s.contact_history),50); self.assertGreater(self.s.motion_history[-1]["rise_m"],0.49)
    def test_zero_relative_air_has_zero_drag(self):
        row=model.drag_force([0,0,0],1.225,1.1,.75); self.assertEqual(row["force_n"],[0,0,0]); self.assertEqual(row["magnitude_n"],0)
    def test_drag_matches_closed_form(self):
        row=model.drag_force([3,4,0],1.2,1.1,.8); self.assertAlmostEqual(row["magnitude_n"],.5*1.2*1.1*.8*25); self.assertLessEqual(abs(row["identity_residual_n"]),1e-12)
    def test_drag_scales_with_velocity_squared(self):
        a=model.drag_force([2,0,0],1,1,1)["magnitude_n"]; b=model.drag_force([6,0,0],1,1,1)["magnitude_n"]; self.assertAlmostEqual(b/a,9)
    def test_drag_vector_rotates_covariantly(self):
        a=model.drag_force([3,4,0],1,1,1)["force_n"]; b=model.drag_force([-4,3,0],1,1,1)["force_n"]; self.assertAlmostEqual(b[0],-a[1]); self.assertAlmostEqual(b[1],a[0])
    def test_temperature_reference_scales_are_one(self):
        self.assertEqual(model.temperature_scales(self.s.environment,20),{"air_density":1,"cable_ea":1,"structure_stiffness":1,"contact_damping":1})
    def test_temperature_scales_are_bounded_and_directional(self):
        cold=model.temperature_scales(self.s.environment,-20); hot=model.temperature_scales(self.s.environment,50); self.assertGreater(cold["air_density"],hot["air_density"]); self.assertGreater(cold["structure_stiffness"],hot["structure_stiffness"]); self.assertTrue(all(.7<=v<=1.3 for v in list(cold.values())+list(hot.values())))
    def test_sdof_matches_closed_form(self):
        self.assertLess(self.audit["sdof_benchmark"]["maximum_analytic_displacement_error_m"],1e-10)
    def test_sdof_energy_never_increases(self):
        self.assertLessEqual(self.audit["sdof_benchmark"]["maximum_step_energy_increase_j"],1e-12)
    def test_sdof_half_step_refinement(self):
        self.assertLess(abs(self.audit["sdof_benchmark"]["final_displacement_m"]-self.audit["sdof_refined"]["final_displacement_m"]),1e-10)
    def test_linear_impact_restitution_matches_analytic(self):
        row=self.audit["linear_impact_benchmark"]; self.assertLess(row["restitution_error"],1e-5); self.assertLess(abs(row["contact_duration_s"]-row["analytic_contact_duration_s"]),1e-6)
    def test_linear_impact_energy_and_momentum_close(self):
        row=self.audit["linear_impact_benchmark"]; self.assertLess(abs(row["energy_residual_j"]),1e-4); self.assertLess(abs(row["momentum_residual_n_s"]),1e-4)
    def test_linear_impact_half_step_refines(self):
        self.assertLess(abs(self.audit["linear_impact_benchmark"]["simulated_restitution"]-self.audit["linear_impact_refined"]["simulated_restitution"]),1e-5)
    def test_penalty_contact_is_unilateral_when_separated(self):
        row=self.audit["external_contacts"]["examples"]["separated"]; self.assertEqual(row["normal_force_n"],0); self.assertEqual(row["friction_magnitude_n"],0)
    def test_penalty_contact_friction_is_capped(self):
        row=self.audit["external_contacts"]["examples"]["sliding"]; self.assertLessEqual(row["friction_magnitude_n"],row["friction_capacity_n"]); self.assertAlmostEqual(row["friction_magnitude_n"],row["friction_capacity_n"])
    def test_nominal_obstacle_is_clear(self):
        row=self.audit["external_contacts"]["nominal_obstacle"]; self.assertFalse(row["collision"]); self.assertGreater(row["minimum_clearance_m"],.2)
    def test_collision_obstacle_is_detected(self):
        row=self.audit["external_contacts"]["collision_obstacle"]; self.assertTrue(row["collision"]); self.assertGreater(row["maximum_penetration_m"],.1)
    def test_ground_clearance_and_wall_envelope_are_explicit(self):
        row=self.audit["external_contacts"]; self.assertGreater(row["minimum_ground_clearance_m"],.2); self.assertGreater(row["maximum_wall_penetration_m"],0)
    def test_crosswinds_are_scalar_mirrors(self):
        cases=self.audit["environment_cases"]; self.assertAlmostEqual(cases["crosswind_plus_12mps_20c"]["maximum_lateral_displacement_m"],cases["crosswind_minus_12mps_20c"]["maximum_lateral_displacement_m"],places=14)
    def test_gust_increases_lateral_displacement(self):
        cases=self.audit["environment_cases"]; self.assertGreater(cases["crosswind_gust_18mps_20c"]["maximum_lateral_displacement_m"],cases["crosswind_plus_12mps_20c"]["maximum_lateral_displacement_m"])
    def test_headwind_increases_wall_deflection(self):
        cases=self.audit["environment_cases"]; self.assertGreater(cases["headwind_12mps_20c"]["maximum_wall_deflection_m"],cases["still_air_20c"]["maximum_wall_deflection_m"])
    def test_temperature_competing_effects_are_not_conflated(self):
        c=self.audit["environment_cases"]; cold=c["crosswind_plus_12mps_cold"]; hot=c["crosswind_plus_12mps_hot"]; self.assertGreater(hot["maximum_left_mount_deflection_m"],cold["maximum_left_mount_deflection_m"]); self.assertGreater(cold["maximum_lateral_displacement_m"],hot["maximum_lateral_displacement_m"])
    def test_all_structure_force_equations_close(self):
        self.assertLessEqual(max(x["maximum_force_residual_n"] for x in self.audit["environment_cases"].values()),1e-9)
    def test_all_structure_deflection_and_load_screens_pass(self):
        for row in self.audit["environment_cases"].values():
            self.assertLess(row["maximum_wall_deflection_m"],.01); self.assertLess(max(row["maximum_left_mount_deflection_m"],row["maximum_right_mount_deflection_m"]),.01); self.assertLess(row["maximum_lateral_displacement_m"],.02); self.assertLess(max(row["wall_force_utilization"],row["left_mount_force_utilization"],row["right_mount_force_utilization"]),1)
    def test_mounts_remain_symmetric(self):
        self.assertLess(max(abs(x["maximum_left_mount_deflection_m"]-x["maximum_right_mount_deflection_m"]) for x in self.audit["environment_cases"].values()),1e-7)
    def test_eighteen_sensitivities_are_finite(self):
        rows=self.audit["sensitivity_cases"]; self.assertEqual(len(rows),18); self.assertTrue(all(math.isfinite(x["maximum_lateral_displacement_m"]) for x in rows.values()))
    def test_softer_structure_increases_mount_deflection(self):
        rows=self.audit["sensitivity_cases"]; soft=rows["wind_0.0_temp_20.0_stiff_0.8"]; stiff=rows["wind_0.0_temp_20.0_stiff_1.2"]; self.assertGreater(soft["maximum_left_mount_deflection_m"],stiff["maximum_left_mount_deflection_m"])
    def test_json_only_wind_change_needs_no_source_edit(self):
        raw=deepcopy(self.s.raw); raw["cases"]["crosswind_plus_12mps_20c"]["wind_m_per_s"]=[8,0,0]; raw["dependencies"]={k:str(v) for k,v in self.s.dependency_paths.items()}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"s.json"; p.write_text(json.dumps(raw),encoding="utf-8"); changed=model.load_scenario(p); audit,_=model.analyze(changed)
        self.assertLess(audit["environment_cases"]["crosswind_plus_12mps_20c"]["drag"]["magnitude_n"],self.audit["environment_cases"]["crosswind_plus_12mps_20c"]["drag"]["magnitude_n"])
    def test_invalid_vectors_properties_and_steps_are_rejected(self):
        with self.assertRaises(model.Stage11AError): model.drag_force([1,2],1,1,1)
        with self.assertRaises(model.Stage11AError): model.drag_force([1,0,0],-1,1,1)
        with self.assertRaises(model.Stage11AError): model.sdof_free_response(mass=0,stiffness=1,damping_ratio=.1,initial_velocity=1,duration=1,dt=.1)
    def test_all_acceptance_gates_pass(self): self.assertEqual(len(self.acceptance),19); self.assertTrue(all(self.acceptance.values()),[k for k,v in self.acceptance.items() if not v])
    def test_failed_gate_cannot_seal_checkpoint(self):
        failed=dict(self.acceptance); failed[next(iter(failed))]=False; self.assertIsNone(model.seal_checkpoint(self.s,self.audit,failed))
    def test_checkpoint_integrity_detects_tampering(self):
        cp=model.seal_checkpoint(self.s,self.audit,self.acceptance); self.assertIsNotNone(cp); assert cp is not None; self.assertEqual(cp["integrity_sha256"],model._integrity(cp)); cp["boundary_summary"]["minimum_ground_clearance_m"]+=1; self.assertNotEqual(cp["integrity_sha256"],model._integrity(cp))
    def test_canonical_artifacts_match_current_sources(self):
        summary=json.loads((CANONICAL/"summary.json").read_text()); cp=json.loads((CANONICAL/"stage_11a_checkpoint.json").read_text()); self.assertEqual(summary["scenario_sha256"],model._sha(SCENARIO)); self.assertEqual(summary["model_sha256"],model._sha(Path(model.__file__).resolve())); self.assertEqual(cp["integrity_sha256"],model._integrity(cp)); self.assertTrue(all(summary["acceptance"].values()))
if __name__=="__main__": unittest.main()
