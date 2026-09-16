import unittest
from dataclasses import replace
import numpy as np
from scripts import carrier_person_free_interval as interval
from scripts.test_carrier_person_join import model


class BodyIntervalTests(unittest.TestCase):
    def test_actual_trajectory_preserves_energy_and_refines(self):
        m=model();y=interval.join.initial(m)
        a,ra=interval.advance(m,y,.001,duty=.05,maximum_step=.0001)
        b,rb=interval.advance(m,y,.001,duty=.05,method='RK45',maximum_step=.00005)
        np.testing.assert_allclose(a,b,atol=1e-7,rtol=1e-7)
        for row in (ra,rb):
            self.assertLess(abs(row['energy_error']),1e-7);self.assertLess(row['momentum_error'],1e-9)
        self.assertGreater(abs(a[m.drive_size+1]-y[m.drive_size+1]),1e-8)

    def test_reject_unsupported_numerics(self):
        m=model();y=interval.join.initial(m)
        for kwargs in ({'duration':.1},{'duration':.001,'method':'Radau'},{'duration':.001,'maximum_step':.01}):
            with self.assertRaises(ValueError):interval.advance(m,y,**kwargs)

    def test_gravity_impulse_is_not_reported_as_conservation_error(self):
        m=model();g=(0.,-9.81,0.)
        m=replace(m,drive=replace(m.drive,mechanical=replace(m.drive.mechanical,carrier=replace(m.drive.mechanical.carrier,gravity=g))),person=replace(m.person,gravity=g))
        y=interval.join.initial(m);_,row=interval.advance(m,y,.0001,maximum_step=.00005)
        self.assertLess(row['momentum_error'],1e-9)
        anchored=replace(m,drive=replace(m.drive,mechanical=replace(m.drive.mechanical,fixed_hook=tuple(y[18:21]))))
        with self.assertRaises(ValueError):interval.advance(anchored,y,.0001,maximum_step=.00005)


if __name__=='__main__':unittest.main()
