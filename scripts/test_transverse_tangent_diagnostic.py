import unittest
import numpy as np
from scripts.transverse_tangent_diagnostic import tangent


class TangentTests(unittest.TestCase):
    def test_known_oscillator_and_unstable_direction(self):
        operator=tangent(lambda q,v:np.array([-4*q[0]-.2*v[0],9*q[1]]),[1.,2.],[.2,.3],[0,1],1e-5)
        np.testing.assert_allclose(operator,np.array([[0,0,1,0],[0,0,0,1],[-4,0,-.2,0],[0,9,0,0]]),atol=1e-9)
        self.assertAlmostEqual(max(np.linalg.eigvals(operator).real),3.,places=8)


if __name__=='__main__':unittest.main()
