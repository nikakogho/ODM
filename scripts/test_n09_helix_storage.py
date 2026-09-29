import unittest
import numpy as np
from numpy.polynomial.legendre import leggauss
from numba import njit
from scripts import n09_helix_storage as h


def quadrature(R,pitch,start,S,end):
    k=pitch/(2*np.pi);rh=np.hypot(R,k);cells=max(1,int(np.ceil(S/rh/np.pi)));x,w=leggauss(16)
    edges=np.linspace(0.,S,cells+1);sigma=(edges[:-1,None]+(x[None,:]+1)*np.diff(edges)[:,None]/2).ravel()
    weights=(np.diff(edges)[:,None]*w[None,:]/2).ravel();theta=end+(sigma-S)/rh
    points=np.column_stack((R*np.cos(theta),R*np.sin(theta),start+k*sigma/rh))
    return points,weights


class Tests(unittest.TestCase):
    def test_moments_and_kinetic_energy_against_independent_material_quadrature(self):
        rng=np.random.default_rng(9030)
        for S in np.geomspace(.01,20.,30):
            R=.0455;pitch=.0055;start=-.1975;end=.7
            first,Q=h.moments(R,pitch,start,S,end);p,w=quadrature(R,pitch,start,S,end)
            np.testing.assert_allclose(first,w@p,atol=3e-14,rtol=1e-10)
            np.testing.assert_allclose(Q,(p*w[:,None]).T@p,atol=3e-14,rtol=1e-10)
            V=rng.normal(size=3);W=rng.normal(size=3)*100;vel=V+np.cross(W,p)
            expected=.5*float(w@np.sum(vel*vel,axis=1));self.assertAlmostEqual(h.energy(S,first,Q,V,W),expected,places=9)
            self.assertGreaterEqual(np.linalg.eigvalsh(Q)[0],-1e-14)

    def test_material_boundary_derivative_has_rotation_and_no_fake_axial_velocity(self):
        R=.0455;pitch=.0055;start=-.1975;S=12.;end=.7;k=pitch/(2*np.pi);rh=np.hypot(R,k)
        first,Q=h.moments(R,pitch,start,S,end);fc,Qc=h.moments(R,pitch,start,S+1e-25j,end)
        point=np.array([R*np.cos(end),R*np.sin(end),start+k*S/rh]);A=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,0.]])
        np.testing.assert_allclose(fc.imag/1e-25,point-A@first/rh,atol=1e-12)
        np.testing.assert_allclose(Qc.imag/1e-25,np.outer(point,point)-(A@Q-Q@A)/rh,atol=1e-12)

    def test_compiled_real_and_complex_parity(self):
        fast=njit(h.moments)
        for S in (3.,12.+1e-25j):
            actual=fast(.0455,.0055,-.1975,S,.7);expected=h.moments(.0455,.0055,-.1975,S,.7)
            for x,y in zip(actual,expected):np.testing.assert_allclose(x,y,atol=1e-14,rtol=1e-12)


if __name__=='__main__':unittest.main()
