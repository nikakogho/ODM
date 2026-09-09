import unittest
import numpy as np
from scipy import sparse
from simulation.scripts.r13_bordered_radau import Factor
from simulation.tests import test_r13_continuous_rotor_contact as fixtures
from simulation.scripts import r13_continuous_rotor_contact as contact


class BorderedRadauTests(unittest.TestCase):
    def test_real_and_complex_physical_linear_solve(self):
        model,y=fixtures.ContinuousRotorTests().fixture(); J=model.jac(0.,y,lambda t:.1)
        rng=np.random.default_rng(131349)
        for shift in (1e5,1e6+2e6j):
            A=sparse.eye(len(y),format='csc')*shift-J; b=rng.normal(size=(len(y),3))
            expected=np.linalg.solve(A.toarray(),b); actual=Factor(A).solve(b)
            np.testing.assert_allclose(actual,expected,rtol=1e-10,atol=1e-10)

    def test_unexpected_long_range_rope_coupling_rejected(self):
        A=sparse.eye(34,format='lil'); A[0,9]=.1
        with self.assertRaises(ValueError): Factor(A.tocsc())

    def test_three_stage_factor_matches_dense(self):
        from simulation.scripts.r13_full_newton_radau import A as tableau
        model,y=fixtures.ContinuousRotorTests().fixture(); size=len(y); eye=sparse.eye(size,format='csc')
        jacobians=[]
        for speed in (.01,.03,-.01):
            state=y.copy(); state[-3]=speed; jacobians.append(model.jac(0.,state,lambda t:.1))
        matrix=sparse.bmat([[(eye if i==j else sparse.csc_matrix((size,size)))-1e-5*tableau[i,j]*jacobians[j] for j in range(3)] for i in range(3)],format='csc')
        # Raw metre/velocity/energy coordinates have condition number ~1e12.
        # Check forward agreement in dimensioned coordinates, as used by the
        # full Newton solver, instead of demanding unattainable raw accuracy.
        physical_scale=np.tile(np.r_[np.full(15,1e-9),np.full(15,1e-5),1e-9,1e-5,1e-9,1e-9],3)
        self.assertGreater(np.linalg.cond(matrix.toarray()),1e10)
        matrix=(sparse.diags(1/physical_scale)@matrix@sparse.diags(physical_scale)).tocsc()
        self.assertLess(np.linalg.cond(matrix.toarray()),1e6)
        rhs=np.random.default_rng(139).normal(size=(3*size,2))
        for scalar in (1.,1.+.2j):
            M=scalar*matrix
            np.testing.assert_allclose(Factor(M,stages=3).solve(rhs),np.linalg.solve(M.toarray(),rhs),rtol=1e-9,atol=1e-9)
        for invalid in (0,True,1.5):
            with self.assertRaises(ValueError): Factor(matrix,stages=invalid)

    def test_force_only_is_bitwise_identical(self):
        model,y=fixtures.ContinuousRotorTests().fixture(); x,v,w=model.unpack(y)
        for speed in (w,0.,-1.):
            args=(x,v,speed,model.rest,model.stiffness,model.radius,model.mu,model.epsilon)
            expected=contact.evaluate(*args)[:3]; actual=contact.values(*args)
            for a,b in zip(actual,expected): np.testing.assert_array_equal(a,b)

    def test_bordered_macro_agrees_and_restarts(self):
        model,y=fixtures.ContinuousRotorTests().fixture(); torque=lambda t:.1
        ordinary,_=model.step(y,0.,1e-6,torque,rtol=1e-8)
        bordered,_=model.step(y,0.,1e-6,torque,rtol=1e-8,banded=True)
        np.testing.assert_allclose(bordered,ordinary,rtol=1e-6,atol=1e-9)
        final,_=model.step(bordered,1e-6,1e-6,torque,rtol=1e-8,banded=True)
        resumed,_=model.step(bordered.copy(),1e-6,1e-6,torque,rtol=1e-8,banded=True)
        np.testing.assert_array_equal(final,resumed)
