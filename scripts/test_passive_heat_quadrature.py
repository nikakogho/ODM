import unittest
import numpy as np
from scripts import passive_heat_quadrature as q


class HeatQuadratureTests(unittest.TestCase):
    def test_positive_polynomial_and_kink_integrals(self):
        value,stats=q.integrate(lambda t:np.array((t*t,max(0.,t-.371))),[0.,1.],1e-10)
        np.testing.assert_allclose(value,(1/3,.5*(1-.371)**2),atol=1e-10,rtol=0.);self.assertGreater(stats['maximum_depth'],0);self.assertLessEqual(stats['error_estimate'],1e-10)

    def test_jump_and_separate_intervals(self):
        value,stats=q.integrate(lambda t:np.array((1. if t>.371 else 0.,2.)),[0.,.2,1.],1e-6)
        np.testing.assert_allclose(value,(.629,2.),atol=1e-6,rtol=0.)

    def test_bad_rates_and_exhausted_budget_rejected(self):
        with self.assertRaises(ValueError):q.integrate(lambda t:np.array((-1.,)),[0.,1.],1e-8)
        with self.assertRaises(q.UnresolvedHeat):q.integrate(lambda t:np.array((max(0.,t-.371),)),[0.,1.],1e-12,maximum_depth=0)


if __name__=='__main__':unittest.main()
