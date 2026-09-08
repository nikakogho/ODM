import unittest
from dataclasses import replace
import numpy as np
from simulation.tests.test_r13_storage_chain import fixture
from simulation.src.odm_sim import r13_reference_solver as m


class ReferenceSolverTests(unittest.TestCase):
    def test_adaptive_matches_guarded_fixed_rk4(self):
        model,s=fixture(); model=replace(model,cable=replace(model.cable,rotor_inertia=.0001))
        v=np.zeros(17); v[14]=5.; start=m.sliding.State(m.sliding.chain.consistent_state(model,s.q,v))
        fixed=start
        for _ in range(8): fixed=m.sliding.step(model,fixed,5e-6)
        adaptive,report=m.advance(model,start,4e-5,settings=m.Settings(rtol=1e-11,atol=1e-13,max_step=2e-5))
        np.testing.assert_allclose(adaptive.mechanical.q,fixed.mechanical.q,atol=1e-11,rtol=0)
        np.testing.assert_allclose(adaptive.mechanical.v,fixed.mechanical.v,atol=1e-9,rtol=0)
        self.assertLess(abs(report['energy_error']),1e-9)
        self.assertAlmostEqual(adaptive.friction_heat,fixed.friction_heat,delta=1e-10)

    def test_repeated_stateless_interval_is_deterministic(self):
        model,s=fixture(); state=m.sliding.State(s)
        a,ra=m.advance(model,state,1e-5); b,rb=m.advance(model,state,1e-5)
        self.assertEqual(a,b); self.assertEqual(ra['evaluations'],rb['evaluations'])
        with self.assertRaises(m.EnergyError): m.Settings(rtol=1e-16)


if __name__=='__main__': unittest.main()
