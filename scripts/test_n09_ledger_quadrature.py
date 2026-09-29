import unittest
import numpy as np
from scripts.n09_ledger_quadrature import integrate_segments


class Tests(unittest.TestCase):
    def test_polynomial_signed_and_positive(self):
        value,info=integrate_segments(lambda t:[t*t,-t],[0.,.2,.8,1.],(0,))
        np.testing.assert_allclose(value,[1/3,-.5],atol=1e-14)
        self.assertEqual(info['refinements'],0)

    def test_offcenter_corner_uses_global_not_leaf_density_budget(self):
        corner=.123456789
        value,info=integrate_segments(lambda t:[abs(t-corner)],[0.,.1,.2,1.],(0,),atol=1e-12,rtol=0.)
        expected=(corner**2+(1-corner)**2)/2
        self.assertAlmostEqual(value[0],expected,delta=2e-12)
        self.assertGreater(info['refinements'],0);self.assertLessEqual(max(info['estimated_error_J']),1e-12)

    def test_whole_and_split_exponential_agree(self):
        for points in ([0.,1.],np.linspace(0.,1.,201)):
            value,_=integrate_segments(lambda t:[np.exp(-30*t)],points,(0,),atol=1e-12)
            self.assertAlmostEqual(value[0],(1-np.exp(-30))/30,delta=1e-12)

    def test_negative_and_bad_intervals_rejected(self):
        with self.assertRaises(ValueError):integrate_segments(lambda t:[-1e-30],[0.,1.],(0,))
        for points in ([0.],[0.,0.],[1.,0.],[0.,float('nan')]):
            with self.assertRaises(ValueError):integrate_segments(lambda t:[t],points,(0,))

    def test_budget_failure_not_suppressed(self):
        with self.assertRaises(RuntimeError):integrate_segments(lambda t:[np.exp(-30*t)],[0.,1.],(0,),max_refinements=0)


if __name__=='__main__':unittest.main()
