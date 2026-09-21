import unittest
import numpy as np
from scripts import phase_transition_interval as e,carrier_person_join as person
from scripts.test_carrier_person_join import model


class PhasePolicyTests(unittest.TestCase):
    def test_constant_callback_and_observation_copy_preserve_state(self):
        m=model();y=person.initial(m);original=y.copy()
        kw=dict(mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=(2,2),caps=(0.,0.),method='RK45',maximum_step=1e-5)
        a,ra=e.advance(m,y,.00002,duty=.03,**kw)
        times=[]
        def policy(t,observation):
            times.append(t);observation[:]=0.
            return .03
        b,rb=e.advance(m,y,.00002,duty_policy=policy,**kw)
        np.testing.assert_array_equal(a,b);np.testing.assert_array_equal(y,original)
        self.assertEqual(ra['energy_error'],rb['energy_error']);self.assertGreater(max(times),0.)

    def test_capacity_callback_parity_and_rejection(self):
        m=model();y=person.initial(m);y[15:18]=0.
        kw=dict(mechanical=m.drive.mechanical,base=person.evaluate,heat_indices=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1],friction_heat_indices=(m.drive_size-2,m.drive_size-1),modes=(0,0),caps=(100.,100.),method='RK45',maximum_step=1e-5)
        a,_=e.advance(m,y,.00002,**kw)
        b,_=e.advance(m,y,.00002,capacity_policy=lambda t,s:(100.,100.),**kw)
        np.testing.assert_array_equal(a,b)
        with self.assertRaises(ValueError):e.advance(m,y,.00002,capacity_policy=lambda t,s:(100.,float('nan')),**kw)


if __name__=='__main__':unittest.main()
