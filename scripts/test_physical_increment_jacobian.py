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


if __name__=='__main__':unittest.main()
