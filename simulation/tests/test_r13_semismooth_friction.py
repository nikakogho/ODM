import unittest
import numpy as np
from simulation.scripts.r13_semismooth_friction import solve


class SemismoothFrictionTests(unittest.TestCase):
    def test_isotropic_exact_disk_solution(self):
        for speed in (0.,.01,10.):
            q=np.array([speed,-speed]); expected=-q/3
            if np.linalg.norm(expected)>.1: expected*=.1/np.linalg.norm(expected)
            value,info=solve(np.eye(2)*3,q,np.zeros(2),1.,np.array([.1]),np.zeros(2))
            np.testing.assert_allclose(value,expected,atol=1e-11)
            self.assertLessEqual(info['residual'],1e-10)

    def test_coupled_all_stick_matches_dense_solve(self):
        rng=np.random.default_rng(131341)
        for count in (2,10,40):
            A=rng.normal(size=(2*count,2*count)); W=A@A.T+np.eye(2*count)
            u=rng.normal(size=2*count); q=rng.normal(size=2*count)*.01
            expected=-np.linalg.solve(W+np.outer(u,u)/.2,q)
            value,info=solve(W,q,u,.2,np.ones(count),np.zeros(2*count))
            np.testing.assert_allclose(value,expected,atol=1e-11)

    def test_zero_bound_enforces_no_impulse(self):
        value,info=solve(np.eye(2),np.ones(2),np.ones(2),.2,np.zeros(1),np.ones(2))
        np.testing.assert_array_equal(value,np.zeros(2))


if __name__=='__main__': unittest.main()
