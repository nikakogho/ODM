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
