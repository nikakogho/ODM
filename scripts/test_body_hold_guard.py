import unittest
from scripts import body_hold_guard as guard
from work.material_runtime import controller
from experiments import variational_supervisor as clock


class BodyHoldGuardTests(unittest.TestCase):
    def test_all_bodies_fresh_and_strict_thresholds(self):
        p=guard.Parameters()
        for linear,angular,stamp,expected in (([0,0],[0,0],1.,True),([0,.05],[0,0],1.,False),([0,0],[.05,0],1.,False),([0,0],[0,0],.99,False)):
            self.assertEqual(guard.assess(p,time=1.,sampled_at=stamp,linear_speeds=linear,angular_speeds=angular)['allow_hold'],expected)
        with self.assertRaises(ValueError):guard.assess(p,time=1.,sampled_at=2.,linear_speeds=[0],angular_speeds=[0])
        with self.assertRaises(ValueError):guard.assess(p,time=1.,sampled_at=1.,linear_speeds=[0,0],angular_speeds=[0])

    def test_moving_body_cannot_enter_hold_even_with_quiet_reel(self):
        p=controller.Parameters(arrest_enabled=False,engagement_delay=0.,hold_duration=.01);s=controller.State();obs=dict(capture_time=0.,tension=100.,payout_speed=0.,hook_speed=0.,gear_line_speed=0.)
        for i in range(1,100):s,command=controller.update(p,s,time=i*.001,allow_hold=False,**obs)
        self.assertIsNone(s.hold_time);self.assertEqual(command['brake'],0.)
        for i in range(100,121):s,command=controller.update(p,s,time=i*.001,allow_hold=True,**obs)
        self.assertIsNotNone(s.hold_time);hold=s.hold_time
        s,command=controller.update(p,s,time=.13,allow_hold=False,**obs)
        self.assertEqual(s.hold_time,hold);self.assertGreater(command['brake'],0.);self.assertIsNone(s.quiet_since)

    def test_digital_clock_uses_eligibility_only_on_due_ticks(self):
        p=clock.Parameters(controller.Parameters(arrest_enabled=False));s=clock.State();obs=dict(capture_time=None,tension=0.,payout_speed=0.,hook_speed=0.,gear_line_speed=0.)
        s=clock.update(p,s,time=0.,allow_hold=False,**obs)
        self.assertEqual(clock.update(p,s,time=.0005,allow_hold=True,**obs),s)
        with self.assertRaises(ValueError):clock.update(p,s,time=.001,allow_hold=1,**obs)


if __name__=='__main__':unittest.main()
