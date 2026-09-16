import unittest
from dataclasses import replace
import numpy as np
from scripts import person_tracking_policy as control,supported_carrier_person as fixture


class PersonTrackingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,cls.y,cls.duty,cls.info=fixture.initial(8)
        cls.policy=control.build(cls.m,cls.y,cls.info['required_output_torque_Nm'])

    def test_mass_compliance_and_equilibrium_current(self):
        self.assertEqual(self.policy.parameters.body_mass,120.)
        self.assertLess(self.policy.parameters.stiffness,40000.)
        self.assertGreater(self.policy.parameters.winch_mass,40.)
        self.assertAlmostEqual(control.command(self.policy,self.m,0.,self.y)['duty'],self.duty,places=12)

    def test_measures_person_not_carrier_and_never_mutates(self):
        y=self.y.copy();saved=y.copy();base=control.command(self.policy,self.m,.1,y)
        np.testing.assert_array_equal(y,saved)
        y[1]+=.01
        self.assertEqual(base,control.command(self.policy,self.m,.1,y))
        y[self.m.drive_size+1]+=.01
        self.assertNotEqual(base['unclipped_target_current'],control.command(self.policy,self.m,.1,y)['unclipped_target_current'])

    def test_person_velocity_limits_and_stop_reference(self):
        y=self.y.copy();y[self.m.drive_size+self.m.person.size+1]=100.
        r=control.command(self.policy,self.m,.7,y)
        self.assertLessEqual(abs(r['target_current']),100.);self.assertLessEqual(abs(r['duty']),1.)
        self.assertAlmostEqual(r['reference_height'],-.47);self.assertAlmostEqual(r['reference_speed'],0.)

    def test_invalid_geometry_and_state_rejected(self):
        for state in (self.y[:-1],np.full_like(self.y,np.nan)):
            with self.assertRaises(ValueError):control.command(self.policy,self.m,0.,state)
        s=self.m.straps[0]
        for straps in ((),(replace(s,chassis_point=(.2,0.,.05)),),tuple(replace(x,damping=0.) for x in self.m.straps)):
            with self.assertRaises(ValueError):control.build(replace(self.m,straps=straps),self.y,self.info['required_output_torque_Nm'])


if __name__=='__main__':unittest.main()
