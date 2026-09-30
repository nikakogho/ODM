import unittest
import numpy as np
from scripts import n10_internal_condensation as c


class Tests(unittest.TestCase):
    def fixture(self,seed=84):
        rng=np.random.default_rng(seed);B=rng.normal(size=(11,11));M=B.T@B+np.eye(11)
        return rng,M,rng.normal(size=11)

    def test_acceleration_and_bias_match_full_solve(self):
        for seed in range(20):
            rng,M,F=self.fixture(seed);port=c.condense(M,F,8);a=np.linalg.solve(port.mass,port.load)
            np.testing.assert_allclose(np.r_[a,port.recover_acceleration(a)],np.linalg.solve(M,F),rtol=1e-12,atol=1e-12)

    def test_acceleration_constraints_match_full_saddle_solve(self):
        rng,M,F=self.fixture();A=rng.normal(size=(3,8));target=rng.normal(size=3);port=c.condense(M,F,8)
        free=np.linalg.solve(port.mass,port.load);R=np.linalg.solve(port.mass,A.T)
        impulse=np.linalg.solve(A@R,target-A@free);a=free+R@impulse;actual=np.r_[a,port.recover_acceleration(a)]
        G=np.c_[A,np.zeros((3,3))];K=np.block([[M,-G.T],[G,np.zeros((3,3))]])
        expected=np.linalg.solve(K,np.r_[F,target])
        np.testing.assert_allclose(actual,expected[:11],atol=1e-12)
        np.testing.assert_allclose(impulse,expected[11:],atol=1e-12)

    def test_impulse_updates_pistons_and_conserves_unforced_momenta(self):
        rng,M,v=self.fixture();A=rng.normal(size=(2,8));after,work,impulse=c.project(M,v,8,A)
        delta=M@(after-v);np.testing.assert_allclose(delta[8:],0.,atol=1e-12)
        np.testing.assert_allclose(delta[:8],A.T@impulse,atol=1e-12)
        np.testing.assert_allclose(A@after[:8],0.,atol=1e-12)
        self.assertGreater(np.linalg.norm(after[8:]-v[8:]),.01)
        self.assertLessEqual(work,0.);self.assertAlmostEqual(work,.5*(after@M@after-v@M@v),delta=1e-12)

    def test_nonzero_constraint_target_work_not_called_heat(self):
        rng,M,_=self.fixture();v=np.zeros(11);A=np.eye(8)[:1]
        after,work,_=c.project(M,v,8,A,[2.]);self.assertGreater(work,0.)
        self.assertAlmostEqual(after[0],2.);self.assertAlmostEqual(work,.5*after@M@after)

    def test_held_body_does_not_change_uncoupled_internal_coordinates(self):
        M=np.diag([2.,3.,.25,.5]);v=np.array([1.,2.,3.,4.]);after,_,_=c.project(M,v,2,np.eye(2))
        np.testing.assert_allclose(after,[0.,0.,3.,4.])

    def test_invalid_masses_and_duplicate_constraints_rejected(self):
        with self.assertRaises(ValueError):c.condense(np.diag([1.,-1.]),np.zeros(2),1)
        with self.assertRaises(ValueError):c.condense(np.array([[1.,1.],[0.,1.]]),np.zeros(2),1)
        with self.assertRaises(ValueError):c.project(np.eye(3),np.zeros(3),2,[[1.,0.],[1.,0.]])


if __name__=='__main__':unittest.main()
