import unittest
import numpy as np
from scipy.linalg import expm
from scipy.integrate import solve_ivp
from scripts import n09_state_balance as balance
from scripts.n09_initialized_bdf import InitializedBDF


class Tests(unittest.TestCase):
    def test_similarity_and_physical_error_weights(self):
        J=np.array([[0.,1.,0.],[-1e12,-1e9,0.],[0.,0.,-2.]])
        scale=balance.prepare(J,.001);A=np.eye(3)-.001*J;B=A*scale[None,:]/scale[:,None]
        self.assertLess(np.linalg.cond(B),np.linalg.cond(A)/1000)
        rng=np.random.default_rng(448);z=rng.normal(size=3);atol=np.array([1e-8,1e-6,1e-8]);rtol=1e-6
        residual=rng.normal(size=3)*1e-8
        np.testing.assert_allclose(residual/(atol+rtol*abs(z)),(residual/scale)/(atol/scale+rtol*abs(z/scale)),rtol=1e-14)
        np.testing.assert_allclose((J*scale[None,:]/scale[:,None])@(z/scale),(J@z)/scale,rtol=1e-14)

    def test_dense_output_matches_exact_linear_solution(self):
        J=np.array([[0.,1.],[-1e8,-1e5]]);scale=balance.prepare(J,.001);initial=np.array([.001,0.])
        B=J*scale[None,:]/scale[:,None]
        s=solve_ivp(lambda t,u:B@u,(0.,.01),initial/scale,method=InitializedBDF,jac=B,atol=np.array([1e-11,1e-8])/scale,rtol=1e-8,dense_output=True)
        self.assertTrue(s.success)
        clock=np.linspace(0,.01,21);actual=balance.physical_values(s.sol(clock),scale)
        expected=np.column_stack([expm(J*t)@initial for t in clock])
        np.testing.assert_allclose(actual,expected,rtol=2e-5,atol=2e-8)
        # SciPy evaluates its dense polynomial at the endpoint; that need not
        # be bitwise identical to its separately stored accepted endpoint.
        np.testing.assert_allclose(balance.physical_values(s.y[:,-1],scale),actual[:,-1],rtol=4*np.finfo(float).eps,atol=0.)

    def test_invalid_reject(self):
        for J,t in (([[float('nan')]],.01),([[1.,2.]],.01),([[1.]],0.)):
            with self.assertRaises(ValueError):balance.prepare(J,t)


if __name__=='__main__':unittest.main()
