import unittest
import numpy as np
from scripts import gear_load_loss as loss,carrier_person_join as person
from scripts.test_carrier_person_join import model


class GearLossTests(unittest.TestCase):
    def test_zero_loss_recovers_original_exactly(self):
        m=model();y=person.initial(m);expected,row=person.evaluate(m,y)
        actual,result=loss.free_evaluator(person.evaluate,loss.Parameters(0.))(m,y)
        np.testing.assert_array_equal(actual,expected);self.assertEqual(result['accounted'],row['accounted'])

    def test_both_directions_passive_with_housing_reaction_and_owned_heat(self):
        m=model();y=person.initial(m);y[7]=.01
        evaluate=loss.free_evaluator(person.evaluate)
        for speed in (-1.,0.,1.):
            y[17]=speed;original=y.copy();old,before=person.evaluate(m,y);new,row=evaluate(m,y)
            heat=row['gear_load_loss_heat_rate_W'];torque=row['gear_load_loss_torque_Nm'];self.assertGreaterEqual(heat,0.)
            self.assertAlmostEqual(heat+torque*speed,0.)
            matrix=person.current.cable.carrier.mass(m.drive.mechanical.carrier,y[:9]);force=np.zeros(9);force[8]=torque
            np.testing.assert_allclose(matrix@(new[9:18]-old[9:18]),force,atol=1e-9)
            delta=new-old;self.assertAlmostEqual(delta[m.drive_size-3],heat)
            np.testing.assert_array_equal(delta[m.drive_size:],np.zeros(m.size-m.drive_size))
            if speed:self.assertGreater(np.linalg.norm(delta[12:15]),0.)
            np.testing.assert_array_equal(y,original)

    def test_wrong_phase_and_invalid_parameters_rejected(self):
        for kwargs in ({'fraction':-.1},{'fraction':float('nan')},{'speed_scale_rad_s':0.}):
            with self.assertRaises(ValueError):loss.Parameters(**kwargs)
        m=model();y=person.initial(m)
        with self.assertRaises(ValueError):loss.free_evaluator(person.evaluate)(m,y,caps=(150.,0.))

    def test_finite_receiver_heat_is_not_overwritten(self):
        base=model();m=loss.receiver.Model(base,(1.1,0.,0.));y=np.r_[person.initial(base),0.];y[7]=.01;y[17]=-.2
        old,_=loss.receiver.evaluate(m,y);new,row=loss.free_evaluator(loss.receiver.evaluate)(m,y)
        np.testing.assert_array_equal(new[base.drive_size:],old[base.drive_size:])
        self.assertGreater(row['gear_load_loss_heat_rate_W'],0.)


if __name__=='__main__':unittest.main()
