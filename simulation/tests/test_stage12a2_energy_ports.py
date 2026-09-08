"""Analytical, adversarial and restart checks; not hardware validation."""
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from simulation.src.odm_sim import stage12a2_energy_ports as m

ROOT=Path(__file__).resolve().parents[1]


class CablePorts(unittest.TestCase):
    def port(self,**kw):
        args=dict(length=4.,chord=4.1,radial=.3,payout=-.2,ea=40000.,termination_k=20000.,cable_c=50.,termination_c=80.)
        args.update(kw)
        return m.cable_energy_port(**args)

    def test_instantaneous_control_volume_identity(self):
        for radial in (-10.,-.1,0.,.1,10.):
            for payout in (-1.,0.,1.):
                for chord in (3.9,4.,4.1):
                    p=self.port(radial=radial,payout=payout,chord=chord)
                    self.assertAlmostEqual(p['stored_energy_rate_w']+p['body_endpoint_power_w']+p['damping_power_w'],p['boundary_power_w']+p['material_flux_power_w'],places=10)

    def test_finite_difference_energy_derivative(self):
        h=1e-7
        p=self.port(); plus=self.port(length=4.-.2*h,chord=4.1+.3*h); minus=self.port(length=4.+.2*h,chord=4.1-.3*h)
        self.assertAlmostEqual((plus['stored_energy_j']-minus['stored_energy_j'])/(2*h),p['stored_energy_rate_w'],places=5)

    def test_slack_has_zero_force_energy_and_loss(self):
        p=self.port(chord=3.)
        for key in ('tension_n','stored_energy_j','damping_power_w','material_flux_power_w'): self.assertEqual(p[key],0.)

    def test_clipped_relaxation_still_dissipates(self):
        p=self.port(radial=-100.)
        self.assertEqual(p['tension_n'],0.)
        self.assertGreater(p['damping_power_w'],0.)

    def test_zero_damping_is_conservative(self):
        self.assertEqual(self.port(cable_c=0.,termination_c=0.)['damping_power_w'],0.)

    def test_retrieval_flux_positive_payout_flux_negative(self):
        self.assertGreater(self.port(payout=-1.)['material_flux_power_w'],0.)
        self.assertLess(self.port(payout=1.)['material_flux_power_w'],0.)

    def test_damping_and_stiffness_use_current_length(self):
        self.assertNotEqual(self.port()['damping_n_s_per_m'],self.port(length=3.)['damping_n_s_per_m'])
        self.assertGreater(self.port(length=3.)['stiffness_n_per_m'],self.port()['stiffness_n_per_m'])

    def test_random_passivity_1000_states(self):
        r=random.Random(1202)
        for _ in range(1000):
            length=r.uniform(.1,20)
            p=self.port(length=length,chord=max(0.,length+r.uniform(-.2,.2)),radial=r.uniform(-20,20),payout=r.uniform(-5,5))
            self.assertGreaterEqual(p['damping_power_w'],0)
            self.assertGreaterEqual(p['tension_n'],0)

    def test_invalid_inputs(self):
        for key,val in [('length',0),('ea',-1),('termination_k',0),('chord',-1),('cable_c',-1),('termination_c',-1),('radial',math.nan),('payout',math.inf),('length',True)]:
            with self.subTest(key=key,val=val),self.assertRaises(m.EnergyError): self.port(**{key:val})


class RotorPorts(unittest.TestCase):
    def gear(self,**kw):
        args=dict(inertia=2.,omega=3.,motor_torque=1.,ratio=4.,eta_motor=.8,eta_backdrive=.7,load_torque=2.,brake_capacity=0.,dt=.1,no_load_torque=.1)
        args.update(kw)
        return m.gearbox_step(**args)

    def test_exact_brake_stop(self):
        p=m.rotor_step(2,3,0,0,4,3)
        self.assertEqual(p['omega_rad_per_s'],0)
        self.assertEqual(p['angle_rad'],2.25)
        self.assertEqual(p['brake_work_j'],9)
        self.assertEqual(p['kinetic_change_j'],-9)
        self.assertEqual(p['residual_j'],0)

    def test_static_brake_no_heat(self):
        p=m.rotor_step(2,0,3,1,4,1)
        self.assertEqual(p['angle_rad'],0); self.assertEqual(p['brake_work_j'],0)

    def test_reversal_is_split(self):
        p=m.rotor_step(1,1,0,3,1,1)
        self.assertEqual(len(p['segments']),2)
        self.assertLess(p['omega_rad_per_s'],0)
        self.assertAlmostEqual(p['residual_j'],0)

    def test_brake_time_partition_invariance(self):
        whole=m.rotor_step(2,3,0,0,4,3)
        a=m.rotor_step(2,3,0,0,4,.7); b=m.rotor_step(2,a['omega_rad_per_s'],0,0,4,2.3)
        for key in ('angle_rad','brake_work_j','kinetic_change_j'): self.assertAlmostEqual(whole[key],a[key]+b[key])

    def test_four_quadrants_passive(self):
        for w in (-3.,3.):
            for torque in (-1.,1.):
                p=self.gear(omega=w,motor_torque=torque)
                self.assertGreaterEqual(p['gearbox_loss_j'],-1e-12)
                self.assertGreaterEqual(p['motor_friction_j'],0)
                self.assertAlmostEqual(p['residual_j'],0)
                self.assertAlmostEqual(p['motor_work_j']-p['motor_friction_j']-p['gearbox_loss_j'],p['drive_work_j'])

    def test_lossless_gearbox(self):
        p=self.gear(eta_motor=1.,eta_backdrive=1.,no_load_torque=0.)
        self.assertAlmostEqual(p['gearbox_loss_j'],0.)

    def test_zero_current_motor_friction_opposes_both_directions(self):
        for w in (-3.,3.):
            p=self.gear(omega=w,motor_torque=0.,load_torque=0.)
            self.assertLess(abs(p['omega_rad_per_s']),abs(w))
            self.assertGreater(p['motor_friction_j'],0)
            self.assertGreater(p['gearbox_loss_j'],0)

    def test_stall_interval_does_no_work(self):
        p=self.gear(omega=0.,load_torque=3.5)
        self.assertEqual(p['mode'],'HOLD'); self.assertEqual(p['motor_work_j'],0.)

    def test_tail_load_can_reverse_sign(self):
        self.assertGreater(self.gear(omega=0.,motor_torque=0.,load_torque=-2.)['omega_rad_per_s'],0)

    def test_exact_gearbox_partition_across_reversal(self):
        kw=dict(omega=1.,motor_torque=-1.,load_torque=0.,dt=2.)
        whole=self.gear(**kw); a=self.gear(**{**kw,'dt':.2}); b=self.gear(**{**kw,'omega':a['omega_rad_per_s'],'dt':1.8})
        for key in ('angle_rad','brake_work_j','motor_friction_j','gearbox_loss_j','kinetic_change_j'): self.assertAlmostEqual(whole[key],a[key]+b[key])

    def test_random_gearbox_2000_states(self):
        rng=random.Random(1212)
        for _ in range(2000):
            p=self.gear(omega=rng.choice([0.,rng.uniform(-10,10)]),motor_torque=rng.uniform(-4,4),load_torque=rng.uniform(-15,15),brake_capacity=rng.uniform(0,8),dt=rng.uniform(.001,3))
            self.assertGreaterEqual(p['gearbox_loss_j'],-1e-10)
            self.assertGreaterEqual(p['brake_work_j'],-1e-10)
            self.assertGreaterEqual(p['motor_friction_j'],-1e-10)
            self.assertLess(abs(p['residual_j']),1e-9)

    def test_invalid_gearbox_inputs(self):
        for key,val in [('inertia',0),('dt',-1),('ratio',0),('eta_motor',1.1),('eta_backdrive',0),('brake_capacity',-1),('no_load_torque',-1),('omega',math.inf)]:
            with self.subTest(key=key),self.assertRaises(m.EnergyError): self.gear(**{key:val})


class OwnedTimeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=m.prior.load_inputs(ROOT/'scenarios/stage_12a1_shared_timeline.json')
        cls.dynamic,cls.initial,cls.eyes,_=m.prior.prepare_reference(cls.inputs)
        cls.case=next(c for c in cls.dynamic.cases if c.name=='nominal_short_supported_ascent')
        cls.nominal=cls.world(); cls.nominal.advance(200)
        cls.document=cls.nominal.snapshot(); cls.result=cls.nominal.run()

    @classmethod
    def world(cls,**kw): return m.EnergyWorld(cls.dynamic,cls.case,cls.initial,cls.eyes,**kw)

    def restore(self,document=None,**kw): return m.EnergyWorld.restore(self.dynamic,self.case,self.eyes,deepcopy(self.document if document is None else document),**kw)

    def test_generated_source_is_reproducible(self):
        spec=importlib.util.spec_from_file_location('extract12a2',ROOT/'scripts/extract_stage12a2_ports.py'); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        self.assertEqual(mod.generate(),(ROOT/'src/odm_sim/stage12a2_owned_kernel.py').read_text())

    def test_legacy_off_switch_exact_saved_trace(self):
        saved=json.loads(self.inputs.stage11b_scenario.dependency_paths['stage10b_motion_history'].read_text())
        comparison=m.prior.compare(saved,self.world(mode='legacy').run().samples)
        self.assertTrue(comparison['exact'],comparison); self.assertEqual(comparison['numeric_values_compared'],21040)

    def test_nominal_completes_without_relaxed_motion_gates(self):
        self.assertTrue(self.result.summary['completed'])
        self.assertLess(self.result.summary['final_rise_error_m'],.004)
        self.assertLess(self.result.summary['maximum_height_overshoot_m'],.061)

    def test_body_energy_residual(self): self.assertLess(self.nominal.energy['maximum_body_residual_j'],1e-4)
    def test_rotor_energy_residual(self): self.assertLess(self.nominal.energy['maximum_rotor_residual_j'],1e-8)
    def test_interface_error_is_visible_not_zeroed(self): self.assertGreater(self.nominal.energy['maximum_interface_mismatch_j'],1e-4)
    def test_thermal_closure(self): self.assertLess(self.result.summary['maximum_thermal_energy_residual_j'],1e-6)
    def test_electrical_closure(self): self.assertLess(self.result.summary['maximum_electrical_power_residual_w'],1e-7)

    def test_snapshot_json_roundtrip(self):
        doc=json.loads(json.dumps(self.document,allow_nan=False)); self.assertEqual(self.restore(doc).snapshot(),doc)

    def test_restart_matches_trace_events_summary_and_ledgers(self):
        w=self.restore(); r=w.run()
        self.assertEqual(r.samples,self.result.samples); self.assertEqual(r.events,self.result.events); self.assertEqual(r.summary,self.result.summary); self.assertEqual(w.energy,self.nominal.energy)

    def test_terminal_restart_is_idempotent(self):
        w=self.restore(self.nominal.snapshot()); self.assertEqual(w.run().summary,self.result.summary)

    def test_no_global_force_routing_in_owned_run(self):
        with patch.object(m.prior.yoke,'_physical_boundary',side_effect=AssertionError('global patch forbidden')),patch.object(m.prior.transition.a5b,'_line_state',side_effect=AssertionError('global force lookup forbidden')):
            w=self.world(); w.advance(25)

    def test_interleaved_worlds_have_separate_memory(self):
        a=self.world(); b=self.world(); a.advance(11); b.advance(7); b.advance(4)
        self.assertEqual(a.snapshot(),b.snapshot()); self.assertIsNot(a.state,b.state)

    def test_wrong_mode_rejected(self):
        with self.assertRaises(m.EnergyError): self.restore(mode='legacy')

    def test_ledger_corruption_rejected_even_after_rehash(self):
        for value in (math.nan,-1.):
            doc=deepcopy(self.document); memory=m.prior.decode_graph(doc['memory']); memory['energy']['brake_work_j']=value
            if math.isnan(value):
                with self.assertRaises(m.prior.TimelineError): m.prior.encode_graph(memory)
                continue
            doc['memory']=m.prior.encode_graph(memory); doc['integrity_sha256']=m.prior.integrity(doc)
            with self.assertRaises(m.EnergyError): self.restore(doc)

    def test_changed_source_rejected(self):
        doc=deepcopy(self.document); doc['sources']['fake']='bad'; doc['integrity_sha256']=m.prior.integrity(doc)
        with self.assertRaises(m.EnergyError): self.restore(doc)

    def test_battery_admissible_drive_and_regen_balance(self):
        d=self.dynamic.i22b.i21.a5b.drive
        for power in (-10.,0.,100.):
            current,voltage,*_=self.nominal.physics.battery_state(d,.5,power)
            self.assertAlmostEqual(current*voltage,power)

    def test_full_battery_regen_requires_new_physics_not_silent_clipping(self):
        with self.assertRaisesRegex(m.EnergyError,'unallocated DC power'): self.nominal.physics.battery_state(self.dynamic.i22b.i21.a5b.drive,1.,-100.)

    def test_excessive_battery_draw_rejected(self):
        with self.assertRaisesRegex(m.EnergyError,'unallocated DC power'): self.nominal.physics.battery_state(self.dynamic.i22b.i21.a5b.drive,.5,1e8)

    def test_inverse_current_four_quadrants(self):
        d=self.dynamic.i22b.i21.a5b.drive
        for torque in (-2.,2.):
            for speed in (-1.,1.):
                current=m.motor_current_command(torque,speed,speed,d)
                p=m.gearbox_step(1.,speed,current*d.motor_kt_n_m_per_a,d.total_ratio,d.gearbox_motoring_efficiency,d.gearbox_backdrive_efficiency,torque,0.,.001,d.motor_kt_n_m_per_a*d.motor_no_load_current_a)
                self.assertAlmostEqual(p['omega_rad_per_s'],speed)

    def test_no_hardware_authorization(self):
        for k in ('hardware_predictive','motion_authorized','support_release_authorized'): self.assertIs(self.document[k],False)

    def test_consistent_default_is_accepted_half_millisecond(self):
        self.assertEqual(self.nominal.dt,.0005)
        self.assertEqual(self.world(mode='legacy').dt,.001)


if __name__=='__main__': unittest.main()
