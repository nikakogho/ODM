import unittest
import random
from dataclasses import replace
from copy import deepcopy
from simulation.src.odm_sim import e04_split_drive as m
from simulation.src.odm_sim.e04_split_drive import split_step

class SplitDriveTests(unittest.TestCase):
    def test_independent_free_motor_and_braked_output(self):
        r=split_step(.002,.001,0.,100.,0.,30.,150.,.1,.001)
        self.assertEqual(r['output']['omega_rad_per_s'],0.)
        self.assertGreater(r['motor']['omega_rad_per_s'],0.)
        self.assertLess(abs(r['residual_j']),1e-12)
    def test_unbraked_output_accelerates_under_load(self):
        r=split_step(.002,.001,0.,0.,0.,30.,0.,0.,.001)
        self.assertAlmostEqual(r['output']['omega_rad_per_s'],-15.)
        self.assertAlmostEqual(r['residual_j'],0.)
    def test_energy_and_partition_for_reversals(self):
        for output in (-10.,0.,10.):
            for motor in (-100.,0.,100.):
                for torque in (-1.,0.,1.):
                    r=split_step(.002,.001,output,motor,torque,30.,40.,.1,.01)
                    self.assertLess(abs(r['residual_j']),1e-10)
                    self.assertGreaterEqual(r['loss_j'],0.)
    def test_invalid_inertia_rejected(self):
        with self.assertRaises(ValueError): split_step(0.,.001,0.,0.,0.,1.,1.,0.,.01)

    def test_missing_phase_extrema_are_not_reported_as_zero(self):
        from simulation.scripts.run_e04_campaign import summary_json
        r,missing=summary_json(dict(minimum=float('inf'),observed=3.))
        self.assertIsNone(r['minimum']); self.assertEqual(missing,['minimum']); self.assertEqual(r['observed'],3.)

    def test_random_split_passivity_1000(self):
        rng=random.Random(403)
        for _ in range(1000):
            r=split_step(rng.uniform(.001,1),rng.uniform(.0001,.01),rng.uniform(-30,30),rng.uniform(-100,100),rng.uniform(-10,10),rng.uniform(-100,100),rng.uniform(0,150),rng.uniform(0,1),rng.uniform(.00001,.1))
            self.assertLess(abs(r['residual_j']),1e-9); self.assertGreaterEqual(r['loss_j'],0.)

class IntegratedSplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=m.e.prior
        cls.d,cls.x,cls.eyes,_=p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
        cls.case=p.ascent.Case('e04_integration')

    def world(self): return m.SplitWorld(self.d,self.case,self.x,self.eyes)

    def test_connected_matches_old_runtime(self):
        a=self.world(); b=m.e.EnergyWorld(self.d,self.case,self.x,self.eyes)
        a.advance(200); b.advance(200)
        self.assertEqual(a.state,b.state)
        self.assertEqual(a.energy,b.energy)

    def test_restart_connected(self):
        a=self.world(); a.advance(201)
        b=m.SplitWorld.restore(self.d,self.case,self.eyes,a.snapshot())
        a.advance(41); b.advance(41)
        self.assertEqual(a.snapshot(),b.snapshot())

    def test_disconnected_braked_restart(self):
        a=self.world(); a.advance(200)
        a.state.axes['left'].clutch_locked=False
        a.advance(1)
        self.assertTrue(a.split_rotors['left']['disconnected'])
        b=m.SplitWorld.restore(self.d,self.case,self.eyes,a.snapshot())
        a.advance(19); b.advance(19)
        self.assertEqual(a.snapshot(),b.snapshot())
        self.assertLess(a.energy['maximum_rotor_residual_j'],1e-8)

    def test_reengagement_is_not_silent_energy_reset(self):
        a=self.world(); a.advance(200)
        axis=a.state.axes['left']; axis.clutch_locked=False; a.advance(1)
        axis.clutch_locked=True
        with self.assertRaisesRegex(ValueError,'synchronization'): a.advance(1)

    def test_tamper_rejected(self):
        a=self.world(); doc=a.snapshot(); doc['rotors']['left']['omega']=1.
        with self.assertRaises(ValueError): m.SplitWorld.restore(self.d,self.case,self.eyes,doc)

    def test_frame_is_actual_geometry(self):
        from simulation.scripts.run_e04_campaign import frame
        a=self.world(); f=frame(a)
        self.assertEqual(f['body_state_26'],list(a.state.body_state_26))
        self.assertEqual(f['lines']['left']['anchor_m'],a.state.projectiles['left'].p)
        self.assertGreater(f['lines']['left']['stored_m'],0.)

    def test_changed_brake_response_rejected(self):
        a=self.world()
        with self.assertRaises(ValueError): m.SplitWorld.restore(self.d,self.case,self.eyes,a.snapshot(),brake_apply_s=.1)

    def test_traction_boundary_is_not_silent_no_slip(self):
        a=self.world(); s=a.base.i21.a5b
        s=replace(s,drive=replace(s.drive,capstan_mu=.01))
        with self.assertRaisesRegex(ValueError,'traction envelope'):
            a.physics.line_state(s,'left',a.state.body_state_26,a.state.projectiles['left'])
