import unittest
import numpy as np
from work.n10_release_load_path import constrain


class ReactionTests(unittest.TestCase):
    def test_single_support_reaction(self):
        acc,force=constrain(np.diag([2.,3.]),np.array([0.,-9.81]),np.array([[0.],[1.]]),np.zeros(1))
        np.testing.assert_allclose(acc,0.,atol=1e-14);self.assertAlmostEqual(force[0],29.43)

    def test_coupled_constraints_match_direct_kkt(self):
        rng=np.random.default_rng(401)
        for _ in range(20):
            A=rng.normal(size=(8,8));M=A.T@A+np.eye(8);G=rng.normal(size=(8,3));f=rng.normal(size=8);target=rng.normal(size=3)
            acc,force=constrain(M,f,G,target)
            result=np.linalg.solve(np.block([[M,-G],[G.T,np.zeros((3,3))]]),np.r_[M@f,target])
            np.testing.assert_allclose(np.r_[acc,force],result,atol=1e-11,rtol=1e-11)
