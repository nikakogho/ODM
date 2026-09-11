import unittest
from dataclasses import replace
import numpy as np
from scripts import supported_weight_fixture as fixture,cable_observation as observation
from experiments import variational_ports as ports,variational_hybrid as hybrid


class SupportedWeightTests(unittest.TestCase):
    def test_analytic_weights_cable_tensions_and_full_equilibrium(self):
        for cells in (1,2,4,8):
            m,env,s,expected=fixture.fixture(cells);q=np.array(s.q);v=np.array(s.v);rows=observation.tension(m.mechanical,q,v)
            np.testing.assert_allclose([r['total'] for r in rows],expected['cell_tension'],atol=3e-8,rtol=0.)
            matrix,mobility,g,acc,target=hybrid.system(m,s,env);brake=g[:,1:2];response=np.linalg.solve(matrix,brake);reaction=-np.linalg.solve(brake.T@response,brake.T@acc)
            residual=matrix@(acc+response@reaction)
            np.testing.assert_allclose(residual,0.,atol=2e-8,rtol=0.)
            # Tiny cable nodal masses amplify coordinate-roundoff force residuals;
            # report equilibrium in force units, with its implied acceleration bound.
            self.assertLessEqual(np.max(abs(acc+response@reaction)),2e-8*np.linalg.norm(np.linalg.inv(matrix),ord=np.inf))
            self.assertLess(reaction[0],0.);self.assertGreater(abs(reaction[0]),10.)

    def test_actual_current_static_hold_and_under_capacity_rejection(self):
        m,env,s,_=fixture.fixture(2);energy=fixture.d.accounted(m,s)+env.potential(s.q)
        after=fixture.d.step(m,s,1e-7,brake_capacity=100.,environment=env)
        np.testing.assert_allclose(after.q,s.q,atol=1e-12,rtol=0.);np.testing.assert_allclose(after.v,s.v,atol=1e-10,rtol=0.)
        self.assertLess(abs(fixture.d.accounted(m,after)+env.potential(after.q)-energy),1e-7)
        with self.assertRaises(fixture.d.CapacityTransition):fixture.d.step(m,s,1e-7,brake_capacity=10.,environment=env)

    def test_editable_mass_and_stiffness_preserve_force_balance(self):
        for mass,carried,ea in ((60.,10.,1e5),(120.,40.,2.5e6),(150.,60.,5e6)):
            m,env,s,expected=fixture.fixture(2,mass,carried,ea);force,_,_=env.evaluate(np.array(s.q),np.array(s.v));matrix,mobility,g,acc,target=hybrid.system(m,s,env);response=np.linalg.solve(matrix,g[:,1]);reaction=-(g[:,1]@acc)/(g[:,1]@response)
            np.testing.assert_allclose(acc+response*reaction,0.,atol=3e-7,rtol=0.);self.assertAlmostEqual(expected['strap_force'],mass*9.81)


if __name__=='__main__':unittest.main()
