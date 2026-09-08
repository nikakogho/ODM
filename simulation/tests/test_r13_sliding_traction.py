import unittest
import numpy as np
from simulation.tests.test_r13_storage_chain import fixture
from simulation.src.odm_sim import r13_sliding_traction as m


class SlidingTractionTests(unittest.TestCase):
    def test_disabled_is_exact_reference(self):
        model,s=fixture(); expected=m.chain.evaluate(model,s); row=m.evaluate(model,m.State(s),m.Traction(mu=0.))
        np.testing.assert_array_equal(row['acceleration'],expected['acceleration'])
        self.assertEqual(row['energy'],expected['energy']); self.assertEqual(row['friction_power_loss'],0.)
        self.assertEqual(m.step(model,m.State(s),1e-5,m.Traction(mu=0.)).mechanical,m.chain.step(model,s,1e-5))

    def test_pressure_is_solved_with_acceleration_and_passive_power(self):
        model,s=fixture(); model,s=m.chain.refine_arc(model,s,2); rng=np.random.default_rng(1318)
        for _ in range(8):
            v=rng.normal(size=len(s.q))*.03; v[14]=float(rng.uniform(-5,5)); state=m.State(m.chain.consistent_state(model,s.q,v))
            row=m.evaluate(model,state); self.assertGreater(row['friction_power_loss'],0.)
            self.assertLess(abs(row['energy_rate']-row['power']-row['constraint_power']+row['friction_power_loss']),1e-11)
            self.assertLess(abs(row['friction_power_identity']),1e-12)
            _,jac=m.chain.constraint(model,np.array(state.mechanical.q))
            base=m.chain.evaluate(model,state.mechanical)
            np.testing.assert_allclose(jac@(row['acceleration']-base['acceleration']),0.,atol=1e-11)

    def test_coupled_sliding_evolution_accounts_heat_and_momentum(self):
        model,s=fixture(); v=np.zeros(17); v[14]=5.; state=m.State(m.chain.consistent_state(model,s.q,v)); initial=m.evaluate(model,state)
        for _ in range(12): state=m.step(model,state,5e-6)
        row=m.evaluate(model,state); mechanical=state.mechanical
        self.assertGreater(state.friction_heat,0.); self.assertLess(mechanical.v[14],5.)
        self.assertLess(abs(row['energy']+state.friction_heat-mechanical.work-mechanical.constraint_work-initial['energy']),1e-8)
        for a,b in zip(initial['momenta'],row['momenta']): np.testing.assert_allclose(a,b,atol=1e-10,rtol=0)

    def test_rest_is_not_mislabeled_static_holding(self):
        model,s=fixture(); row=m.evaluate(model,m.State(s))
        np.testing.assert_array_equal(row['traction_force'],np.zeros(17))
        self.assertEqual(row['friction_power_loss'],0.)
        # A kinetic regularization supplies no static traction at zero slip.

    def test_unresolved_friction_regularization_is_rejected(self):
        model,s=fixture()
        with self.assertRaisesRegex(m.EnergyError,'regularization timestep'):
            m.step(model,m.State(s),1e-5,m.Traction(velocity_scale=1e-8))


if __name__=='__main__': unittest.main()
