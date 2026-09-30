import unittest
from dataclasses import replace
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import n10_sealed_mounted_pneumatic as r


class Tests(unittest.TestCase):
    def test_rotation_chart_derivative_matches_body_angular_velocity(self):
        for phi in (np.zeros(3),np.array([1e-5,2e-5,-1e-5]),np.array([.2,-.1,.3])):
            omega=np.array([.1,.3,-.2]);rate=r.rotation_rate(phi,omega);h=1e-6
            numerical=(Rotation.from_rotvec(phi+h*rate).as_matrix()-Rotation.from_rotvec(phi-h*rate).as_matrix())/(2*h)
            expected=Rotation.from_rotvec(phi).as_matrix()@r.mechanics.skew(omega)
            np.testing.assert_allclose(numerical,expected,atol=1e-9,rtol=0)
        with self.assertRaises(ValueError):r.rotation_rate(np.array([np.pi,0.,0.]),omega)
    def test_held_housing_matches_original_projected_gravity_plant(self):
        p,m,y=r.fixture();y[6:12]=0.;R=Rotation.from_rotvec(y[3:6]).as_matrix()
        projected=np.array([0.,-9.81,0.])@(R@np.asarray(m.axis_body));plant=replace(p,piston_gravity=float(projected))
        expected=r.gas.evaluate(plant,y[12:],r.gas.Control())[0]
        actual=r.ports(p,m,y,True)[0]
        np.testing.assert_array_equal(actual[:12],np.zeros(12));np.testing.assert_allclose(actual[12:],expected,atol=1e-10,rtol=0)
    def test_relative_kinetic_energy_is_not_counted_twice(self):
        p,m,y=r.fixture();y[6:12]=0.;y[17]=0.;a=r.totals(p,m,y)[0];y[17]=.2;b=r.totals(p,m,y)[0]
        self.assertAlmostEqual(b-a,.5*p.piston_mass*.2**2,delta=1e-10)


if __name__=='__main__':unittest.main()
