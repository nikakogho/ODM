import unittest
import numpy as np
from simulation.src.odm_sim import r13_coulomb_modes as m
from simulation.src.odm_sim import r13_contact_mobility as reference


class CoulombModeTests(unittest.TestCase):
    def test_acceleration_dependent_pressure_has_analytic_solution(self):
        row=m.choose([[1.]],[0.],[1.],[[1.]],[1.],[[.1]],[.5],[.3])
        self.assertEqual(row['modes'],(1,)); self.assertAlmostEqual(row['acceleration'][0],.7/1.03,places=12)
        self.assertAlmostEqual(row['forces'][0],-.3*row['normal'][0],places=12)
        held=m.choose([[1.]],[0.],[.1],[[1.]],[1.],[[.1]],[.5],[.3])
        self.assertEqual(held['modes'],(0,)); self.assertAlmostEqual(held['acceleration'][0],0.,places=12)

    def test_dependent_contacts_redistribute_before_declaring_failure(self):
        row=m.choose([[1.]],[0.],[1.],[[1.,1.]],[1.,1.],[[0.],[0.]],[.1,1.],[.08,.8])
        self.assertEqual(row['modes'],(0,0)); self.assertLessEqual(abs(row['forces'][0]),.1+1e-10)
        self.assertAlmostEqual(sum(row['forces']),-1.,places=10)

    def test_matches_independent_three_rotor_modes(self):
        rng=np.random.default_rng(1320); j=np.array(((1.,0.,0.),(-1.,1.,0.),(0.,-1.,1.)))
        for _ in range(150):
            p=np.diag(rng.uniform(.1,3.,3)); force=rng.normal(size=3); v=rng.normal(size=3)
            if rng.uniform()<.5: v[:]=0.
            static=rng.uniform(.1,2.,3); kinetic=static*rng.uniform(.2,.9,3)
            modes,friction,a=reference.choose_mode(p,v,force,j,static,kinetic)
            got=m.choose(p,v,p@force,j,np.ones(3),np.zeros((3,3)),static,kinetic)
            np.testing.assert_allclose(got['acceleration'],a,atol=1e-9,rtol=1e-9)
            np.testing.assert_allclose(got['forces'],-friction,atol=1e-9,rtol=1e-9)
            self.assertGreaterEqual(got['power_loss'],0.)

    def test_partial_stick_is_not_all_or_nothing(self):
        row=m.choose(np.eye(2),[0.,1.],[.1,0.],np.eye(2),[1.,1.],np.zeros((2,2)),[.5,.5],[.3,.3])
        self.assertEqual(row['modes'],(0,1)); np.testing.assert_allclose(row['acceleration'],(0.,-.3),atol=1e-12)

    def test_contact_loss_budget_and_invalid_values_are_explicit(self):
        with self.assertRaisesRegex(m.EnergyError,'no admissible'):
            m.choose([[1.]],[1.],[0.],[[1.]],[1.],[[-1.]],[2.],[2.])
        with self.assertRaisesRegex(m.EnergyError,'search budget'):
            m.choose([[1.]],[0.],[1.],[[1.]],[1.],[[0.]],[.5],[.3],max_modes=1)
        with self.assertRaises(m.EnergyError): m.choose([[1.]],[0.],[0.],[[1.]],[1.],[[0.]],[.1],[.2])


if __name__=='__main__': unittest.main()
