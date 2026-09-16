import unittest
import numpy as np
from scripts import carrier_locked_interval as c
from scripts.test_carrier_current_join import fixture


class LockedIntervalTests(unittest.TestCase):
    def test_exact_lock_and_timestep_refinement(self):
        m=fixture()
        for clutch,brake in ((True,False),(False,True),(True,True)):
            y=c.current.initial(m,speed=0. if brake else .05)
            if clutch:y[17]=y[15]/c.static.c.geometry(m.mechanical.carrier,y[6])[0]
            a,ra=c.advance(m,y,.0002,clutch=clutch,brake=brake,duty=.05,maximum_step=1e-5)
            b,rb=c.advance(m,y,.0002,clutch=clutch,brake=brake,duty=.05,maximum_step=5e-6,method='RK45')
            np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-8)
            self.assertLess(abs(ra['energy_error']),1e-7);self.assertLess(abs(rb['energy_error']),1e-7)
            if clutch:self.assertLess(abs(a[17]-a[15]/c.static.c.geometry(m.mechanical.carrier,a[6])[0]),1e-12)
            if brake:self.assertEqual(a[6],y[6]);self.assertEqual(a[15],0.)

    def test_reject_capacity_without_mutating_input(self):
        m=fixture();y=c.current.initial(m,speed=0.);saved=y.copy()
        with self.assertRaises(c.CapacityTransition):c.advance(m,y,.0002,brake=True,caps=(0.,0.))
        np.testing.assert_array_equal(y,saved)

    def test_no_silent_projection(self):
        m=fixture();y=c.current.initial(m,speed=.1)
        with self.assertRaises(ValueError):c.advance(m,y,.0002,brake=True)


if __name__=='__main__':unittest.main()
