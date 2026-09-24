import unittest
import numpy as np
from scripts.resolved_cable_modes import matrices,trajectory
from scripts.resolved_cable_reference import fixture,evaluate


class Tests(unittest.TestCase):
    def test_stiffness_matches_force_derivative(self):
        n=8;p,mass,k=matrices(n);model,L,added,y,f=fixture(n)
        rng=np.random.default_rng(8);d=rng.normal(size=len(mass));d/=np.linalg.norm(d)
        eps=1e-7;offset=np.r_[eps*d,np.zeros_like(d)]
        plus=evaluate(model,L,added,y+offset,f)[0][len(mass):]
        minus=evaluate(model,L,added,y-offset,f)[0][len(mass):]
        np.testing.assert_allclose((plus-minus)*mass/(2*eps),-k@d,rtol=1e-7,atol=1e-4)

    def test_translation_nullspace_and_symmetry(self):
        p,m,k=matrices(16)
        np.testing.assert_array_equal(k,k.T)
        for direction in np.eye(3):np.testing.assert_allclose(k@np.tile(direction,17),0,atol=1e-9)

    def test_initial_state_and_linear_energy(self):
        p,m,k=matrices(8);q,v=trajectory(8,[0.,.01,.1,1.2]);q=q.reshape(4,-1);v=v.reshape(4,-1)
        np.testing.assert_allclose(q[0],0,atol=1e-16)
        expected=(.001*np.sin(np.pi*np.arange(9)/8)[:,None]*np.array([0.,1.,0.])).ravel()
        np.testing.assert_allclose(v[0],expected,atol=1e-16)
        e=.5*np.sum(v*v*m,axis=1)+.5*np.einsum('ti,ij,tj->t',q,k,q)
        np.testing.assert_allclose(e,e[0],rtol=1e-7,atol=1e-15)
