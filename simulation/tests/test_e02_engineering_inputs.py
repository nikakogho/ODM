from copy import deepcopy
from dataclasses import replace
import unittest
from simulation.src.odm_sim import e02_engineering_inputs as e


class EngineeringInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inputs=e.p.load_inputs(e.p.ROOT/'scenarios/stage_12a1_shared_timeline.json')
        cls.d,cls.x,cls.eyes,_=e.p.prepare_reference(inputs)
        cls.config=e.export_reference(cls.d,cls.x,cls.eyes)

    def changed(self,fn=lambda c:None):
        c=deepcopy(self.config); fn(c); return e.adapt(self.d,self.x,self.eyes,c)

    def test_nominal_derived_values(self):
        d,x,eyes,r=self.changed(); a=d.i22b.i21.a5b
        self.assertEqual(a.body.total_mass_kg,160.)
        self.assertEqual(a.body.lower_mass_kg,78.)
        self.assertAlmostEqual(a.drive.battery_resistance_ohm,.105)
        self.assertEqual(eyes,self.eyes)
        for a,b in zip(a.body.lower_inertia_local_kg_m2,self.d.i22b.i21.a5b.body.lower_inertia_local_kg_m2): self.assertAlmostEqual(a,b)

    def test_mass_changes_body_drive_and_pretension(self):
        d,x,eyes,r=self.changed(lambda c:c['person'].update(mass_kg=90.))
        self.assertEqual(d.i22b.i21.a5b.body.total_mass_kg,130.)
        self.assertEqual(d.i22b.i21.a5b.drive.moving_mass_kg,130.)
        self.assertLess(r['initial_target_each_n'],self.changed()[-1]['initial_target_each_n'])

    def test_joint_geometry_preserves_common_joint_and_requested_com(self):
        d,x,eyes,r=self.changed(lambda c:c['body'].update(joint_to_upper_com_local_m=[0.,.4,0.]))
        kin=e.p.body._kinematics(d.i22b.i21.a5b.body,x.body_state_26)
        self.assertLess(e.p.body.norm(e.p.body.sub(kin['com'],self.config['geometry']['initial_com_world_m'])),1e-12)
        audit=e.p.yoke._infinitesimal_audit(d,x,.0001,eyes)
        self.assertLess(audit['initial_joint_position_gap_m'],1e-12)

    def test_cell_topology_updates_all_derived_pack_quantities(self):
        d,*_=self.changed(lambda c:c['battery'].update(series=12,parallel=3)); drive=d.i22b.i21.a5b.drive
        self.assertAlmostEqual(drive.battery_full_ocv_v,50.4); self.assertAlmostEqual(drive.battery_resistance_ohm,.06)
        self.assertEqual(drive.battery_pack_capacity_a_h,13.5)
        self.assertAlmostEqual(drive.regen_taper_start_v,49.2)

    def test_gear_and_radius_are_consistent_across_layers(self):
        d,x,_,r=self.changed(lambda c:c['drive'].update(gearbox_ratio=12.,capstan_radius_m=.04))
        a=d.i22b.i21.a5b; self.assertEqual(a.capstan_radius_m,a.drive.capstan_radius_m)
        self.assertEqual(r['total_ratio'],12.)
        self.assertAlmostEqual(a.output_equivalent_mass_kg,a.drive.output_inertia_kg_m2/.04**2)
        for p in x.projectiles.values(): self.assertAlmostEqual(p.output_angle_rad*.04,p.paid_length_m)

    def test_receiver_move_keeps_retained_pose_relative_to_receiver(self):
        def change(c): c['geometry']['left_receiver_world_m']=[v+.01 for v in c['geometry']['left_receiver_world_m']]
        d,x,_,_=self.changed(change)
        delta=e.p.body.sub(x.projectiles['left'].p,self.x.projectiles['left'].p)
        for v in delta: self.assertAlmostEqual(v,.01)
        self.assertEqual(x.projectiles['right'].p,self.x.projectiles['right'].p)

    def test_pretension_is_actual_series_law_not_stale_formula(self):
        d,x,eyes,r=self.changed(lambda c:c['cable'].update(ea_n=1e6,termination_stiffness_n_per_m=5e5))
        physics=e.energy.PhysicsPorts(eyes,'consistent')
        for side in e.p.SIDES:
            line=physics.line_state(d.i22b.i21.a5b,side,x.body_state_26,x.projectiles[side])
            self.assertAlmostEqual(line['tension'],r['initial_target_each_n'],places=6)

    def test_no_mutation_or_history_reuse(self):
        before=e.p.plain(self.x); config=deepcopy(self.config); self.changed()
        self.assertEqual(e.p.plain(self.x),before); self.assertEqual(self.config,config)
        d,x,*_=self.changed(); self.assertIsNot(x,self.x); self.assertIsNot(d,self.d)

    def test_strict_unknown_missing_boolean_nonfinite_and_allocations(self):
        changes=[lambda c:c.update(typo=1),lambda c:c['drive'].pop('gearbox_ratio'),lambda c:c['person'].update(mass_kg=True),
                 lambda c:c['body'].update(lower_radius_gyration_m=[float('nan'),1.,1.]),lambda c:c['equipment'].update(lower_fraction=1.1),
                 lambda c:c['battery'].update(series=12.5),lambda c:c['drive'].update(motor_kv_rpm_per_v=190),
                 lambda c:c['geometry'].update(left_eye_lower_local_m=[1,2])]
        for change in changes:
            with self.subTest(change=change),self.assertRaises(e.InputError): self.changed(change)

    def test_impossible_voltage_length_and_support_rejected(self):
        for change in (lambda c:c['battery'].update(series=24),lambda c:c['cable'].update(available_length_each_m=.1),
                       lambda c:c['geometry'].update(left_receiver_world_m=[-1,-5,8],right_receiver_world_m=[1,-5,8])):
            with self.assertRaises(e.InputError): self.changed(change)

    def test_historical_drive_restriction_remains(self):
        with self.assertRaises(ValueError): replace(self.d.i22b.i21.a5b.drive,battery_series=12)

    def test_impossible_principal_inertias_rejected(self):
        with self.assertRaises(e.InputError): self.changed(lambda c:c['body'].update(lower_radius_gyration_m=[10.,1.,1.]))

    def test_changed_input_rejects_old_restart(self):
        d,x,eyes,_=self.changed(); case=e.p.ascent.Case('input-restart')
        w=e.energy.EnergyWorld(d,case,x,eyes); w.advance(11); snapshot=w.snapshot()
        r=e.energy.EnergyWorld.restore(d,case,eyes,snapshot); self.assertEqual(r.snapshot(),snapshot)
        d2,x2,eyes2,_=self.changed(lambda c:c['drive'].update(gearbox_ratio=12.))
        with self.assertRaises(e.energy.EnergyError): e.energy.EnergyWorld.restore(d2,case,eyes2,snapshot)
