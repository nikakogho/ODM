import unittest
import numpy as np
from work.n09_offaxis_minimum import gradient_check,equilibrium_ok


class GradientContract(unittest.TestCase):
    def test_anisotropic_quadratic(self):
        A=np.diag([1.,30.,700.]);x=np.array([.2,-.3,.5])
        self.assertTrue(gradient_check(lambda z:(float(z@A@z/2),A@z),x,np.eye(3))['passed'])

    def test_incorrect_force_is_rejected(self):
        self.assertFalse(gradient_check(lambda z:(float(z@z/2),-z),np.ones(3),np.eye(3))['passed'])

    def test_light_nodes_need_acceleration_gate_too(self):
        self.assertFalse(equilibrium_ok(3.9e-7,.0112))
        self.assertTrue(equilibrium_ok(1e-9,1e-5))


if __name__=='__main__':unittest.main()
