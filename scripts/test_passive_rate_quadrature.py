import unittest
import numpy as np
from scripts.passive_rate_quadrature import integrate


class PassiveQuadratureTests(unittest.TestCase):
    def test_positive_and_signed_polynomials(self):
        np.testing.assert_allclose(integrate(lambda t:[t*t,-t],0.,1.,(0,)),[1/3,-.5],atol=1e-14)

    def test_negative_passive_rate_is_not_clipped(self):
        with self.assertRaises(ValueError):integrate(lambda t:[-1e-30],0.,1.,(0,))

    def test_resolved_peak_and_budget(self):
        rate=lambda t:[np.exp(-30*t)]
        self.assertAlmostEqual(integrate(rate,0.,1.,(0,))[0],(1-np.exp(-30))/30,places=12)
        with self.assertRaises(RuntimeError):integrate(rate,0.,1.,(0,),max_depth=0)


if __name__=='__main__':unittest.main()
