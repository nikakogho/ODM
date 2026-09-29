import unittest
import numpy as np
from numba import njit
from experiments import variational_compiled
from scripts import n09_phased_carriage as c


class Tests(unittest.TestCase):
    def test_mapping_virtual_work_and_mass_energy(self):
        rng=np.random.default_rng(9073);center=np.array([.1,.2,-.03]);slope=np.array([0.,-.02,0.]);mass=.692
        for _ in range(30):
            q=rng.normal(size=15);q[3:6]*=.2;q[6]=rng.uniform(.6,16.);v=rng.normal(size=15);force=rng.normal(size=3)
            p,B=c.point(q,center,slope,8.);expected=np.zeros_like(B)
            for k in range(len(q)):
                z=q.astype(complex);z[k]+=1e-25j;expected[:,k]=c.point(z,center,slope,8.)[0].imag/1e-25
            np.testing.assert_allclose(B,expected,atol=1e-12)
            self.assertAlmostEqual((B.T@force)@v,force@(B@v),places=12)
            M=c.delta_mass(q,center,slope,8.,mass)
            self.assertAlmostEqual(.5*v@M@v,c.delta_kinetic(q,v,center,slope,8.,mass),places=12)
            gravity=np.array([0.,-9.81,0.]);_,B0=c.point(q,center,np.zeros(3),8.)
            gradient=np.zeros(len(q))
            for k in range(len(q)):
                z=q.astype(complex);z[k]+=1e-25j;gradient[k]=c.delta_potential(z,center,slope,8.,mass,gravity).imag/1e-25
            np.testing.assert_allclose(-gradient,mass*(B-B0).T@gravity,atol=1e-12)

    def test_zero_travel_recovers_existing_rigid_inventory(self):
        q=np.zeros(15);q[6]=8.;v=np.ones(15);center=np.array([.1,.2,-.03]);zero=np.zeros(3)
        np.testing.assert_array_equal(c.delta_mass(q,center,zero,8.,.692),0.)
        self.assertEqual(c.delta_kinetic(q,v,center,zero,8.,.692),0.)
        self.assertEqual(c.delta_potential(q,center,zero,8.,.692,np.array([0.,-9.81,0.])),0.)

    def test_compiled_complex_mass_parity(self):
        q=np.zeros(7,dtype=complex);q[3:6]=[.1,.2,.3];q[6]=8.+1e-25j
        args=(np.array([.1,.2,-.03]),np.array([0.,-.02,0.]),8.,.692)
        np.testing.assert_allclose(njit(c.delta_mass)(q,*args),c.delta_mass(q,*args),atol=1e-12)


if __name__=='__main__':unittest.main()
