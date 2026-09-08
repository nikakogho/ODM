import unittest
import numpy as np
from simulation.src.odm_sim import r13_coulomb_modes as m


class CoulombEventTests(unittest.TestCase):
    def test_acceleration_dependent_contact_stop_is_localized(self):
        row=m.advance([[1.]],[1.],[0.],[[1.]],[1.],[[.1]],[.5],[.3],5.)
        self.assertAlmostEqual(row['events'][0]['time'],1.03/.3,places=12)
        self.assertAlmostEqual(row['velocity'][0],0.,places=12)
        self.assertAlmostEqual(row['heat'][0],.5,places=12)
        self.assertEqual(row['zero_contacts'],(0,))

    def test_random_energy_and_restart_semigroup(self):
        rng=np.random.default_rng(1322); j=np.array(((1.,0.,0.),(-1.,1.,0.),(0.,-1.,1.)))
        for _ in range(150):
            masses=rng.uniform(.1,3.,3); p=np.diag(1/masses); v=rng.normal(size=3); force=rng.normal(size=3)
            static=rng.uniform(.1,2.,3); kinetic=static*.7; n0=np.ones(3); na=np.zeros((3,3)); dt=float(rng.uniform(.001,2.))
            whole=m.advance(p,v,force,j,n0,na,static,kinetic,dt)
            first=m.advance(p,v,force,j,n0,na,static,kinetic,dt*.37)
            second=m.advance(p,first['velocity'],force,j,n0,na,static,kinetic,dt*.63,known_zero=first['zero_contacts'])
            np.testing.assert_allclose(whole['velocity'],second['velocity'],atol=1e-9,rtol=1e-9)
            np.testing.assert_allclose(whole['heat'],first['heat']+second['heat'],atol=1e-9,rtol=1e-9)
            error=.5*np.sum(masses*(whole['velocity']**2-v**2))+sum(whole['heat'])-whole['external_work']-whole['numerical_projection_work']
            self.assertLess(abs(error),1e-9)

    def test_dependent_contact_stops_then_restarts_with_full_zero_memory(self):
        p=np.array([[1.]]); j=np.array([[1.,1.]])
        row=m.advance(p,[1.],[0.],j,[1.,1.],np.zeros((2,1)),[.1,1.],[.08,.8],2.)
        self.assertEqual(row['zero_contacts'],(0,1)); self.assertAlmostEqual(sum(row['heat']),.5,places=12)
        continued=m.advance(p,row['velocity'],[.5],j,[1.,1.],np.zeros((2,1)),[.1,1.],[.08,.8],1.,known_zero=row['zero_contacts'])
        self.assertAlmostEqual(continued['velocity'][0],0.,places=12); self.assertLess(sum(continued['heat']),1e-20)


if __name__=='__main__': unittest.main()
