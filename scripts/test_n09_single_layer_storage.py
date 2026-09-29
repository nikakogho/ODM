import unittest
import numpy as np
from numba import njit
from experiments import variational_winding as w,variational_compiled
from scripts import n09_single_layer_storage as s
from scripts.test_n09_helix_storage import quadrature


class Tests(unittest.TestCase):
    def test_mass_and_energy_match_explicit_material_velocity_integral(self):
        rng=np.random.default_rng(9081);axis=np.array([0.,1.,0.]);radial=np.array([1.,0.,0.]);center=np.array([.13,.2,-.09]);rho=.015
        for _ in range(15):
            q=rng.normal(size=7);q[3:6]*=.3;q[6]=rng.uniform(.6,18.);v=rng.normal(size=7)
            args=(20.,.0455,.0055,-.1975,axis,radial,center,rho);M=s.mass(q,*args)
            p,weights=quadrature(args[1],args[2],args[3],20.-q[6],0.)
            R,J=w.rotation(q[3:6]);B=R@np.column_stack((radial,np.cross(axis,radial),axis));world=p@B.T
            angular=J@v[3:6]+R@axis*v[6]/np.hypot(.0455,.0055/(2*np.pi))
            vc=v[:3]+np.cross(J@v[3:6],R@center);vel=vc+np.cross(angular,world)
            expected=.5*rho*float(weights@np.sum(vel*vel,axis=1))
            self.assertAlmostEqual(.5*v@M@v,expected,places=11)
            self.assertAlmostEqual(s.kinetic(q,v,*args),expected,places=11)
            np.testing.assert_allclose(M,M.T,atol=1e-13);self.assertGreaterEqual(np.linalg.eigvalsh(M)[0],-1e-12)
            gravity=np.array([0.,-9.81,0.]);U=-rho*weights@(world+q[:3]+R@center)@gravity
            self.assertAlmostEqual(s.potential(q,*args,gravity),U,places=11)

    def test_compiled_complex_mass_and_energy_parity(self):
        q=np.zeros(7);q[3:6]=[.1,.2,.3];q[6]=8.;q=q.astype(complex);q[6]+=1e-25j;v=np.arange(7)*.1
        args=(20.,.0455,.0055,-.1975,np.array([0.,1.,0.]),np.array([1.,0.,0.]),np.array([.13,.2,-.09]),.015)
        fast=njit(s.mass);np.testing.assert_allclose(fast(q,*args),s.mass(q,*args),rtol=1e-12,atol=1e-12)
        self.assertAlmostEqual((.5*v@s.mass(q,*args)@v).imag/1e-25,s.kinetic(q,v,*args).imag/1e-25,places=10)


if __name__=='__main__':unittest.main()
