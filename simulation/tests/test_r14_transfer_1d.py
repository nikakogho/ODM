from dataclasses import replace
import json
import unittest
from simulation.src.odm_sim import r14_transfer_1d as m

class TransferTests(unittest.TestCase):
    def test_initial_energy_is_declared_launcher_work(self):
        p=m.Parameters(); self.assertAlmostEqual(m.energy(p,m.initial(p)),78.75)
    def test_no_launcher_no_motion(self):
        p=m.Parameters(launch_peak_force=0.); s=m.initial(p)
        for _ in range(100): s=m.step(p,s)
        self.assertEqual(s.x,p.initial_length); self.assertEqual(s.paid,p.initial_length)
        self.assertEqual(s.clutch_heat,0.); self.assertFalse(s.captured)
    def test_capture_preserves_velocity_and_potential(self):
        p=m.Parameters(); s=m.initial(p)
        while not s.captured:
            old=s; s=m.step(p,s)
            self.assertLess(s.tick,10000)
        self.assertGreater(s.v,1.)
        self.assertEqual(m.energy(p,s),m.energy(p,replace(s,captured=False,capture_tick=-1)))
        self.assertEqual(s.drive_u,0.)
        self.assertLess(s.maximum_energy_residual,.01)
    def test_delay_separates_capture_from_engagement(self):
        p=m.Parameters(); s=m.initial(p)
        while not s.captured: s=m.step(p,s)
        at=s.capture_tick
        while s.tick<at+int(p.engagement_delay/p.dt):
            self.assertEqual(s.drive_u,0.); self.assertEqual(s.clutch_heat,0.)
            s=m.step(p,s)
    def test_restart_during_engagement(self):
        p=m.Parameters(); s=m.initial(p)
        while not s.captured or s.tick<s.capture_tick+700: s=m.step(p,s)
        self.assertGreater(s.clutch_heat,0.)
        other=m.restore(p,json.loads(json.dumps(m.snapshot(p,s))))
        for _ in range(200): s=m.step(p,s); other=m.step(p,other)
        self.assertEqual(s,other)
    def test_oversized_step_rejected(self):
        with self.assertRaises(ValueError): m.Parameters(dt=.01)
    def test_parameter_change_rejected(self):
        p=m.Parameters(); doc=m.snapshot(p,m.initial(p))
        with self.assertRaises(ValueError): m.restore(replace(p,target_tension=101.),doc)
    def test_bad_state_rejected(self):
        p=m.Parameters(); s=m.initial(p)
        for change in (dict(capture_tick=0),dict(captured=True,capture_tick=1),dict(clutch_heat=-1.),dict(paid=0.),dict(tick=True)):
            with self.subTest(change=change),self.assertRaises(ValueError): m.step(p,replace(s,**change))
    def test_no_capture_with_insufficient_energy(self):
        p=m.Parameters(launch_peak_force=1.); s=m.initial(p)
        for _ in range(2000): s=m.step(p,s)
        self.assertFalse(s.captured); self.assertEqual(s.drive_work,0.)
    def test_locked_hold_has_no_artificial_heat_or_drift(self):
        p=m.Parameters(); x=p.receiver_position-p.target_tension/p.receiver_stiffness
        s=m.State(10000,x,0.,x-p.target_tension/p.cable_stiffness,0.,0.,True,0)
        for _ in range(100): s=m.step(p,s)
        self.assertAlmostEqual(s.u,0.,places=12)
        self.assertEqual(s.clutch_heat,0.)
        self.assertAlmostEqual(s.x,x,places=12)

if __name__=='__main__': unittest.main()
