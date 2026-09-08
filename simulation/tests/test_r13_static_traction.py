import unittest
import numpy as np
from simulation.tests.test_r13_storage_chain import fixture
from simulation.src.odm_sim import r13_static_traction as m


def prepared():
    model,s=fixture(); model,s=m.sliding.chain.refine_arc(model,s,2)
    base=m.sliding.chain.evaluate(model,s); force=-base['mass']@base['acceleration']
    return model,s,force


class StaticTractionTests(unittest.TestCase):
    def test_balanced_rest_has_zero_heat_and_feasible_forces(self):
        model,s,force=prepared(); row=m.solve(model,s,.3,.2,force)
        self.assertTrue(row['feasible']); self.assertLess(abs(row['brake_torque']),1e-10)
        self.assertLess(np.max(abs(row['forces'])),1e-10)
        self.assertEqual(row['contact_force_power'],0.); self.assertEqual(row['brake_power'],0.)

    def test_finite_brake_capacity_and_signed_force_domain(self):
        model,s,force=prepared()
        for sign in (-1,1):
            applied=force.copy(); applied[14]+=sign*.05
            row=m.solve(model,s,.3,.1,applied); self.assertTrue(row['feasible'])
            self.assertAlmostEqual(row['brake_torque'],-sign*.05,delta=1e-9)
            self.assertFalse(m.solve(model,s,.3,.001,applied)['feasible'])

    def test_material_load_can_hold_then_exceeds_friction_capacity(self):
        model,s,force=prepared(); applied=force.copy(); applied[12]-=.1; applied[13]-=.1
        row=m.solve(model,s,.5,.2,applied); self.assertTrue(row['feasible'])
        self.assertGreater(np.max(abs(row['forces'])),.01)
        self.assertLess(row['sticking_acceleration_residual'],1e-7)
        self.assertLess(row['constraint_acceleration_change'],1e-9)
        self.assertFalse(m.solve(model,s,0.,.2,applied)['feasible'])
        applied=force.copy(); applied[12]-=100.; applied[13]-=100.
        self.assertFalse(m.solve(model,s,.5,.2,applied)['feasible'])

    def test_independent_highs_methods_agree_on_feasibility(self):
        model,s,force=prepared(); force[12]-=.1; force[13]-=.1
        rows=[m.solve(model,s,.5,.2,force,method=method) for method in ('highs-ds','highs-ipm')]
        self.assertTrue(all(row['feasible'] for row in rows))
        for row in rows: self.assertLess(row['capacity_violation'],1e-8)

    def test_sliding_and_underresolved_inputs_are_not_holding_claims(self):
        model,s,force=prepared(); v=list(s.v); v[14]=.1
        with self.assertRaisesRegex(m.EnergyError,'sticking domain'): m.solve(model,m.sliding.chain.State(s.q,tuple(v)),.5,.2,force)
        base,s0=fixture(); refined,s0=m.sliding.chain.refine_arc(base,s0,8)
        with self.assertRaisesRegex(m.EnergyError,'contact resolution'): m.solve(refined,s0,.5,.2)

    def test_random_load_methods_and_momentum_certificates(self):
        model,s,balanced=prepared(); rng=np.random.default_rng(1319)
        for _ in range(20):
            force=balanced.copy(); force[12:14]+=rng.uniform(-.15,.15,2); force[14]+=float(rng.uniform(-.02,.02))
            rows=[m.solve(model,s,.5,.2,force,method=method) for method in ('highs-ds','highs-ipm')]
            self.assertEqual(rows[0]['feasible'],rows[1]['feasible'])
            for row in rows:
                if not row['feasible']: continue
                mass=m.sliding.chain.integrals(model,np.array(s.q))[0]; pdot=mass@row['acceleration']
                np.testing.assert_allclose(pdot[:3]+pdot[3:6]+pdot[6:9],force[:3]+force[3:6]+force[6:9],atol=1e-9)


if __name__=='__main__': unittest.main()
