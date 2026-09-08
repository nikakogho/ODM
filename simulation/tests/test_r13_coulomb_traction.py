import unittest
import numpy as np
from simulation.tests.test_r13_static_traction import prepared
from simulation.src.odm_sim import r13_coulomb_traction as m


class CoulombTractionTests(unittest.TestCase):
    def test_finite_brake_holding_matches_static_feasibility(self):
        model,s,force=prepared(); force[12]-=.1; force[13]-=.1
        row=m.evaluate(model,s,m.Contact(mu_static=.5,brake_torque=.1),force)
        self.assertTrue(all(mode==0 for mode in row['modes']))
        reference=m.static.solve(model,s,.5,.1,force)
        self.assertTrue(reference['feasible'])
        np.testing.assert_allclose(row['acceleration'],reference['acceleration'],atol=1e-9,rtol=0)
        self.assertAlmostEqual(row['brake_torque'],reference['brake_torque'],delta=1e-9)
        self.assertEqual(row['friction_power_loss'],0.)

    def test_no_brake_does_not_become_an_infinite_lock(self):
        model,s,force=prepared(); force[12]-=.1; force[13]-=.1
        row=m.evaluate(model,s,m.Contact(mu_static=.5,brake_torque=0.),force)
        self.assertEqual(row['modes'][-1],2); self.assertEqual(row['brake_torque'],0.)
        self.assertGreater(abs(row['acceleration'][14]),.01)

    def test_insufficient_brake_slips_with_its_actual_capacity(self):
        model,s,force=prepared(); force[12]-=.1; force[13]-=.1
        row=m.evaluate(model,s,m.Contact(mu_static=.5,brake_torque=.0001),force)
        self.assertIn(row['modes'][-1],(-1,1)); self.assertAlmostEqual(abs(row['brake_torque']),.0001,places=12)

    def test_signed_sliding_power_and_momentum(self):
        model,s,force=prepared(); rng=np.random.default_rng(1321)
        for _ in range(6):
            v=rng.normal(size=len(s.q))*.03; v[14]=float(rng.uniform(-2,2)); state=m.sliding.chain.consistent_state(model,s.q,v)
            row=m.evaluate(model,state,m.Contact(),force)
            self.assertGreater(row['friction_power_loss'],0.)
            self.assertLess(abs(row['energy_rate']-row['power']-row['constraint_power']+row['friction_power_loss']),1e-9)
            self.assertLess(row['force_residual'],1e-9)


if __name__=='__main__': unittest.main()
