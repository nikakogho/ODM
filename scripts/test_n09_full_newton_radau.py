import unittest
import numpy as np
from scipy.integrate import solve_ivp
from scipy.integrate._ivp import radau
from scripts.n09_full_newton_radau import A,C,full_newton,FullNewtonRadau


class Tests(unittest.TestCase):
    def test_collocation_coefficients_integrate_polynomials(self):
        for degree in range(3):np.testing.assert_allclose(A@C**degree,C**(degree+1)/(degree+1),atol=1e-15,rtol=0)
        np.testing.assert_allclose(A[-1],[(16-np.sqrt(6))/36,(16+np.sqrt(6))/36,1/9],atol=1e-15,rtol=0)

    def test_stage_solve_matches_independent_linear_block_solution(self):
        M=np.array([[-1000.,300.],[0.,-2.]]);y=np.array([1.,-2.]);h=.03
        ok,count,Z,_=full_newton(lambda t,x:M@x,lambda t,x,f:M,0.,y,h,np.zeros((3,2)),np.ones(2),1e-11)
        ref=np.linalg.solve(np.eye(6)-h*np.kron(A,M),(h*np.outer(A@np.ones(3),M@y)).ravel()).reshape(3,2)
        self.assertTrue(ok);np.testing.assert_allclose(Z,ref,atol=1e-12,rtol=1e-12)

    def test_nonlinear_stage_residual_is_small(self):
        fun=lambda t,y:-1000*np.maximum(y,0.)
        jac=lambda t,y,f:np.diag(np.where(y>0,-1000.,0.))
        y=np.array([.1,-.1]);h=.02
        ok,_,Z,_=full_newton(fun,jac,0.,y,h,np.zeros((3,2)),np.ones(2),1e-10)
        self.assertTrue(ok)
        np.testing.assert_allclose(Z-h*A@np.array([fun(t,y+z) for t,z in zip(C*h,Z)]),0.,atol=1e-10)

    def test_integrator_and_hook_restoration(self):
        original=radau.solve_collocation_system
        result=solve_ivp(lambda t,y:-30*y,[0.,.5],[1.],method=FullNewtonRadau,jac=lambda t,y:np.array([[-30.]]),rtol=1e-8,atol=1e-11)
        self.assertTrue(result.success);self.assertAlmostEqual(result.y[0,-1],np.exp(-15),delta=2e-11)
        self.assertIs(radau.solve_collocation_system,original);self.assertFalse(FullNewtonRadau.busy)

    def test_invalid_trial_is_rejected_not_accepted(self):
        rejects=[]
        def fun(t,y):
            if max(abs(y))>2:raise ValueError('Projected reaction residual')
            return -10*y
        ok,_,Z,_=full_newton(fun,lambda t,y,f:np.array([[-10.]]),0.,np.array([1.]),.1,np.full((3,1),100.),np.ones(1),1e-10,on_domain_reject=lambda:rejects.append(1))
        self.assertTrue(ok);self.assertEqual(len(rejects),1);self.assertTrue(np.all(abs(1+Z)<2))

    def test_unrelated_failure_propagates_and_hook_restores(self):
        original=radau.solve_collocation_system
        def fun(t,y):
            if t>0:raise ValueError('unrelated implementation defect')
            return -y
        with self.assertRaisesRegex(ValueError,'unrelated'):
            solve_ivp(fun,[0.,.1],[1.],method=FullNewtonRadau,jac=lambda t,y:np.array([[-1.]]),first_step=.001)
        self.assertIs(radau.solve_collocation_system,original);self.assertFalse(FullNewtonRadau.busy)

    def test_convergence_on_last_iteration_returns_finite_rate(self):
        ok,n,Z,rate=full_newton(lambda t,y:-2*y,lambda t,y,f:np.array([[-2.]]),0.,np.array([1.]),.1,np.zeros((3,1)),np.ones(1),1e-10,maximum_iterations=1)
        self.assertTrue(ok);self.assertEqual(n,1);self.assertTrue(np.isfinite(rate))

    def test_forced_fallback_full_integrator(self):
        from unittest.mock import patch
        original=radau.solve_collocation_system
        def failed(fun,t,y,h,Z0,scale,tol,*linear):return False,2,Z0,None
        with patch.object(radau,'solve_collocation_system',failed):
            result=solve_ivp(lambda t,y:-30*y,[0.,.1],[1.],method=FullNewtonRadau,jac=lambda t,y:np.array([[-30.]]),rtol=1e-8,atol=1e-11)
        self.assertTrue(result.success);self.assertAlmostEqual(result.y[0,-1],np.exp(-3),delta=2e-9)
        self.assertIs(radau.solve_collocation_system,original);self.assertFalse(FullNewtonRadau.busy)
