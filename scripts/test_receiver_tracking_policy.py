import unittest
from dataclasses import replace
import numpy as np
from scripts import receiver_tracking_policy as control,supported_carrier_person as fixture
from scripts import compliant_receiver_person as receiver,carrier_person_join as person


def setup():
    ideal,y,duty,info=fixture.initial(8);reaction=person.evaluate(ideal,y,duty,(150.,0.))[1]['anchor_reaction']
    free=replace(ideal,drive=replace(ideal.drive,mechanical=replace(ideal.drive.mechanical,fixed_hook=None)))
    m=receiver.Model(free,tuple(map(float,y[18:21]+reaction/1e5)))
    return ideal,m,np.r_[y,0.],duty,info['required_output_torque_Nm']


class ReceiverPolicyTests(unittest.TestCase):
    def test_series_design_and_exact_hold_command(self):
        ideal,m,y,duty,torque=setup();old=control.person.build(ideal,y[:-1],torque);p=control.build(m,y,torque)
        self.assertAlmostEqual(1/p.parameters.stiffness,1/old.parameters.stiffness+1/m.stiffness[1])
        self.assertLess(p.parameters.stiffness,old.parameters.stiffness)
        original=y.copy();request=control.command(p,m,0.,y)
        self.assertAlmostEqual(request['duty'],duty,places=9)
        self.assertIsNone(m.base.drive.mechanical.fixed_hook);np.testing.assert_array_equal(y,original)

    def test_rigid_limit_and_finite_current_command(self):
        ideal,m,y,_,torque=setup();old=control.person.build(ideal,y[:-1],torque)
        stiff=replace(m,stiffness=(1e12,)*3);p=control.build(stiff,y,torque)
        self.assertLess(abs(p.parameters.stiffness/old.parameters.stiffness-1),1e-6)
        request=control.command(p,stiff,.3,y);self.assertLessEqual(abs(request['target_current']),100.);self.assertLessEqual(abs(request['duty']),1.)

    def test_invalid_geometry_and_moving_initial_receiver_rejected(self):
        _,m,y,_,torque=setup()
        with self.assertRaises(ValueError):control.build(replace(m,anchor=(.01,m.anchor[1],0.)),y,torque)
        y[22]=.001
        with self.assertRaises(ValueError):control.build(m,y,torque)


if __name__=='__main__':unittest.main()
