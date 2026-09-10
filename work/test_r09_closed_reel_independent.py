from dataclasses import replace
import unittest
import numpy as np
from . import r09_closed_reel_independent as j


class ClosedReelExperimentTests(unittest.TestCase):
    def test_both_donor_branches_match_independent_constraint_derivative(self):
        m=j.Model()
        for speed in (.1,-.1):
            y=j.initial(m,stretch=1.01,speed=speed);y[6]=.02
            dy,_=j.evaluate(m,y);full=j.expand(m,y);df,_=j.reference.evaluate(m,full)
            size=3*(m.cells+1);eps=1e-7
            independent=(j.expand(m,y+eps*dy)-j.expand(m,y-eps*dy))/(2*eps)
            np.testing.assert_allclose(independent[2+size:5+size],df[2+size:5+size],atol=2e-8,rtol=0.)

    def test_no_constrained_velocity_is_stored_or_projected(self):
        m=j.Model();y=j.initial(m,stretch=1.01,speed=-.1)
        self.assertEqual(len(y),6*m.cells+4)
        for _ in range(100):y=j.step(m,y,1e-5)
        full=j.expand(m,y);size=3*(m.cells+1)
        np.testing.assert_array_equal(full[2:5],np.zeros(3))
        np.testing.assert_array_equal(full[2+size:5+size],y[1]*(full[5:8]/(y[0]/m.cells)))

    def test_recovery_of_quiet_straight_transport_energy(self):
        for speed in (.1,-.1):
            m=j.Model();y=j.initial(m,stretch=1.01,speed=speed);e=j.evaluate(m,y)[1]['accounted']
            for _ in range(100):y=j.step(m,y,1e-5)
            self.assertLess(abs(j.evaluate(m,y)[1]['accounted']-e),1e-9)

    def test_mass_inventory_independent_of_paid_length(self):
        m=j.Model()
        for length in (.1,1.,10.,24.):
            y=j.initial(m,length=length)
            row=j.evaluate(m,y)[1]
            self.assertEqual(row['total_mass'],.825)

    def test_spatial_rotation_covariance(self):
        m=j.Model();y=j.initial(m,stretch=1.01,speed=.1)
        angle=.73;rot=np.array(((np.cos(angle),-np.sin(angle),0.),(np.sin(angle),np.cos(angle),0.),(0.,0.,1.)))
        def rotate(y):
            result=y.copy();size=3*m.cells
            result[2:2+size]=(y[2:2+size].reshape(-1,3)@rot.T).ravel()
            result[2+size:2+2*size]=(y[2+size:2+2*size].reshape(-1,3)@rot.T).ravel()
            return result
        q=rotate(y)
        for _ in range(100):
            y=j.step(m,y,1e-5,hook_force=(1.,0.,0.));q=j.step(m,q,1e-5,hook_force=tuple(rot@np.array((1.,0.,0.))))
        np.testing.assert_allclose(q,rotate(y),atol=1e-12,rtol=1e-10)

    def test_spatial_and_temporal_guards(self):
        m=j.Model();y=j.initial(m)
        with self.assertRaises(ValueError):j.step(m,y,.1)
        with self.assertRaises(ValueError):j.evaluate(m,j.initial(m,length=26.))


if __name__=='__main__':unittest.main()
