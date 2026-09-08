"""Cache lifetime and ownership must not affect simulation state or restart."""
import json
import math
import unittest
import numpy as np
from simulation.src.odm_sim import r13_arc_material as arc
from simulation.src.odm_sim import r13_finite_inventory as finite
from simulation.tests.test_r13_finite_inventory import fixture


class ArcCacheTests(unittest.TestCase):
    def tearDown(self):
        arc.clear_numerical_caches()

    def test_basis_exact_complex_and_returned_arrays_owned(self):
        for degree in (1,2,4,8,32):
            for u in (0.,.17,1.,.17+1e-25j):
                expected=np.array([math.comb(degree,k)*u**k*(1-u)**(degree-k) for k in range(degree+1)])
                np.testing.assert_array_equal(arc.basis(degree,u),expected)
                original=arc.derivative_basis(degree,u)
                arc.basis(degree,u)[:]=999
                arc.derivative_basis(degree,u)[:]=999
                np.testing.assert_array_equal(arc.basis(degree,u),expected)
                np.testing.assert_array_equal(arc.derivative_basis(degree,u),original)
                arc.clear_numerical_caches()
                np.testing.assert_array_equal(arc.basis(degree,u),expected)
                np.testing.assert_array_equal(arc.derivative_basis(degree,u),original)

    def test_cold_warm_evicted_complex_integrals_exact(self):
        nodes,weights=np.polynomial.legendre.leggauss(8); nodes=(nodes+1)/2; weights=weights/2
        rng=np.random.default_rng(13306)
        for degree in (1,2,4,8):
            for _ in range(10):
                controls=np.cumsum(rng.uniform(.01,.1,degree+1)).astype(complex)
                controls[1]+=1e-25j
                arc.clear_numerical_caches()
                a=arc.elastic_integral(controls,.4,100.,nodes,weights)
                self.assertEqual(a,arc.elastic_integral(controls,.4,100.,nodes,weights))
                for u in np.linspace(0.,1.,1100): arc.basis(degree,u)
                self.assertLessEqual(arc._basis.cache_info().currsize,1024)
                self.assertEqual(a,arc.elastic_integral(controls,.4,100.,nodes,weights))
                arc.clear_numerical_caches()
                self.assertEqual(a,arc.elastic_integral(controls,.4,100.,nodes,weights))

    def test_restart_across_inventory_event_with_cache_cleared(self):
        model,start=fixture(.3)
        before=finite.step(model,start,.5e-6)
        snapshot=json.loads(json.dumps(finite.snapshot(model,before)))
        expected=finite.step(model,before,1.5e-6,event_tolerance=1e-12)
        arc.clear_numerical_caches()
        actual=finite.step(model,finite.restore(model,snapshot),1.5e-6,event_tolerance=1e-12)
        self.assertEqual(expected,actual)


if __name__=='__main__': unittest.main()
