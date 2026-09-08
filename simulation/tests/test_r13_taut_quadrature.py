import unittest
import numpy as np
from simulation.src.odm_sim import r13_taut_quadrature as m


class TautQuadratureTests(unittest.TestCase):
    def test_known_two_boundaries_and_degenerate_spans(self):
        tangent=lambda u: np.array((.5+2*(u-.5)**2,0.,0.))
        self.assertEqual(m.intervals(tangent),())
        tangent=lambda u: np.array((.8+2*(u-.5)**2,0.,0.))
        actual=m.intervals(tangent); root=np.sqrt(.1)
        np.testing.assert_allclose(actual,((0.,.5-root),(.5+root,1.)),atol=1e-13)
        self.assertEqual(m.intervals(lambda u: np.array((1.1,0.,0.))),((0.,1.),))
        self.assertEqual(m.intervals(lambda u: np.array((1.,0.,0.))),())

    def test_quadratic_tangent_elastic_polynomial_exact(self):
        nodes,weights=np.polynomial.legendre.leggauss(4); nodes=(nodes+1)/2; weights=weights/2
        # The taut parts' energy is a quartic polynomial, integrated exactly.
        tangent=lambda u: np.array((.8+2*(u-.5)**2,0.,0.))
        result=m.elastic_integral(tangent,100.,2.,nodes,weights)
        polynomial=np.polynomial.Polynomial((.3,-2.,2.))**2
        primitive=polynomial.integ(); expected=0.
        for a,b in m.intervals(tangent): expected+=100.*(primitive(b)-primitive(a))
        self.assertAlmostEqual(result,expected,delta=1e-13)

    def test_complex_gradient_includes_correct_moving_boundary(self):
        nodes,weights=np.polynomial.legendre.leggauss(16); nodes=(nodes+1)/2; weights=weights/2
        def energy(x): return m.elastic_integral(lambda u: np.array((x+2*(u-.5)**2,.02*u,0.)),100.,2.,nodes,weights)
        for x in (.6,.8,.95,1.01):
            gradient=np.imag(energy(x+1e-25j))/1e-25
            finite=(energy(x+1e-6)-energy(x-1e-6))/2e-6
            self.assertAlmostEqual(float(gradient),float(finite),delta=1e-7)


if __name__=='__main__': unittest.main()
