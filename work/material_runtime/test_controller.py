from dataclasses import replace
import unittest
from . import controller as c


class ControllerTests(unittest.TestCase):
    def observe(self,p,s,time,**kw):
        values=dict(time=time,capture_time=0.,tension=100.,payout_speed=0.,hook_speed=0.,gear_line_speed=0.)
        values.update(kw);return c.update(p,s,**values)

    def test_capture_at_zero_is_not_treated_as_missing(self):
        s,u=self.observe(c.Parameters(),c.State(),.1)
        self.assertAlmostEqual(u['capacity'],5.);self.assertEqual(u['brake'],10.)
        self.assertEqual(u['request'],0.);self.assertIsNone(s.quiet_since)

    def test_release_requires_both_reel_and_gear_synchronization(self):
        for overrides in (dict(payout_speed=.1),dict(gear_line_speed=.1)):
            s,u=self.observe(c.Parameters(),c.State(),.3,**overrides)
            self.assertIsNone(s.arrest_release_time);self.assertEqual(u['brake'],10.)
        s,u=self.observe(c.Parameters(),c.State(),.3)
        self.assertEqual(s.arrest_release_time,.3);self.assertEqual(u['brake'],0.)
        self.assertEqual(u['request'],-100.)

    def test_quiet_timer_resets_and_restart_preserves_latches(self):
        p=c.Parameters();s,_=self.observe(p,c.State(),.3)
        s,_=self.observe(p,s,.35,tension=103.)
        self.assertIsNone(s.quiet_since)
        s,_=self.observe(p,s,.4);s,_=self.observe(p,s,.51)
        self.assertEqual(s.hold_time,.51)
        self.assertEqual(self.observe(p,s,.6),self.observe(p,replace(s),.6))
        s,u=self.observe(p,s,.6,tension=150.)
        self.assertEqual(u['brake'],10.);self.assertEqual(s.hold_time,.51)

    def test_no_capture_no_actuation(self):
        s,u=self.observe(c.Parameters(),c.State(),3.,capture_time=None)
        self.assertEqual(u,dict(capacity=0.,request=0.,brake=0.))

    def test_invalid_parameters_and_future_events_rejected(self):
        with self.assertRaises(ValueError):c.Parameters(hold_ramp=0.)
        with self.assertRaises(ValueError):c.Parameters(arrest_enabled=1)
        with self.assertRaises(ValueError):self.observe(c.Parameters(),c.State(hold_time=1.),.5)
        with self.assertRaises(ValueError):self.observe(c.Parameters(),c.State(),.5,tension=float('nan'))

    def test_approach_governor_is_bounded_and_requires_explicit_distance(self):
        p=c.Parameters(approach_enabled=True)
        with self.assertRaises(ValueError):self.observe(p,c.State(),.1,capture_time=None)
        s,u=self.observe(p,c.State(),.1,capture_time=None,remaining_distance=.1,radius=.04,payout_speed=20.)
        self.assertEqual(u['brake'],10.);self.assertEqual(u['capacity'],0.)
        s,u=self.observe(p,c.State(),.1,capture_time=None,remaining_distance=3.,radius=.04,payout_speed=1.)
        self.assertEqual(u['brake'],0.)


if __name__=='__main__':unittest.main()
