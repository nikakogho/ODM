import unittest
from dataclasses import replace
import numpy as np
from scripts import rotating_motion_policy as control,ideal_supported_inventory as fixture


class MotionPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,cls.y,cls.duty,cls.info=fixture.initial(8)
        cls.policy=control.build(cls.m,cls.y,cls.info['required_output_torque_Nm'])

    def test_actual_hold_duty_recovered_and_state_not_mutated(self):
        saved=self.y.copy();row=control.command(self.policy,self.m,0.,self.y)
        self.assertAlmostEqual(row['duty'],self.duty,places=12)
        np.testing.assert_array_equal(self.y,saved)
        self.assertAlmostEqual(row['target_current'],self.info['phase_current_A'],places=10)

    def test_command_limits_for_large_errors_and_final_reference(self):
        for height in (-10.,10.):
            y=self.y.copy();y[1]=height
            row=control.command(self.policy,self.m,.4,y)
            self.assertLessEqual(abs(row['duty']),1.);self.assertLessEqual(abs(row['target_current']),100.)
        final=control.command(self.policy,self.m,.7,self.y)
        self.assertAlmostEqual(final['reference_height'],.03,places=12)
        self.assertAlmostEqual(final['reference_speed'],0.,places=12)

    def test_unsupported_layout_and_invalid_state_rejected(self):
        with self.assertRaises(ValueError):control.build(replace(self.m,mechanical=replace(self.m.mechanical,fixed_hook=None)),self.y,-100.)
        for state in (self.y[:-1],np.full_like(self.y,np.nan)):
            with self.assertRaises(ValueError):control.command(self.policy,self.m,.1,state)
        with self.assertRaises(ValueError):replace(self.policy,current_limit=120.)


if __name__=='__main__':unittest.main()
