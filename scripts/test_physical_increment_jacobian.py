import unittest
import numpy as np
from scripts import physical_increment_jacobian as j


class PhysicalIncrementTests(unittest.TestCase):
    def test_resolves_large_origin_small_increment(self):
        origin=np.array([1.,50.,.001]);matrix=np.array([[2.5e6,0.,1.],[0.,1.,2.]])
        def rhs(t,z):return matrix@(origin+z)
        np.testing.assert_allclose(j.evaluate(rhs,0.,np.zeros(3),origin),matrix,atol=2e-4,rtol=1e-8)
        tiny=np.sqrt(np.finfo(float).eps)*1e-11
        np.testing.assert_array_equal(rhs(0.,np.array([tiny,0.,0.])),rhs(0.,np.zeros(3)))

    def test_rejects_invalid_shapes_or_scales(self):
        with self.assertRaises(ValueError):j.evaluate(lambda t,z:z,0.,np.zeros(2),np.zeros(3))
        with self.assertRaises(ValueError):j.evaluate(lambda t,z:z,0.,np.zeros(2),np.zeros(2),1e-20)
        for scales in ([1.], [1.,0.], [1.,float('nan')]):
            with self.assertRaises(ValueError):j.evaluate(lambda t,z:z,0.,np.zeros(2),np.zeros(2),characteristic_scales=scales)

    def test_pneumatic_contact_derivative_uses_length_units(self):
        from scripts import n10_pneumatic as p
        plant=p.aggregate(p.Parameters(),2);origin=p.initial(plant);origin[4]=-4e-8
        scales=np.ones(10);scales[[0,2,6]]=.001;scales[4]=.001;scales[5]=.1
        rhs=lambda t,z:p.evaluate(plant,origin+z,p.Control(exhaust_blocked=True))[0]
        jac=j.evaluate(rhs,0.,np.zeros(10),origin,characteristic_scales=scales)
        pressure=p.gas(plant,origin)[2];volume=plant.dead_volume+plant.piston_area*origin[4]
        exact=-(plant.spring_stiffness+plant.pad_stiffness+pressure*plant.piston_area**2/volume)/plant.piston_mass
        self.assertAlmostEqual(jac[5,4]/exact,1.,delta=1e-7)
        # The historical one-metre floor crosses the contact branch here.
        old=j.evaluate(rhs,0.,np.zeros(10),origin)
        self.assertGreater(abs(old[5,4]/exact-1),.1)


if __name__=='__main__':unittest.main()
