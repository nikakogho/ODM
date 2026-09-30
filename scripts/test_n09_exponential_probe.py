import unittest
import numpy as np
from work import n09_swivel_exponential_probe as a


class Tests(unittest.TestCase):
    def test_zero_generator_and_constant_force_exact(self):
        A=np.zeros((2,2));ops=a.operators(A,.1);u=np.array([1.,2.]);f=np.array([3.,4.])
        np.testing.assert_allclose(a.step(A,ops,u,lambda x:f),u+.1*f,atol=1e-15)
    def test_stiff_linear_limit_retains_fast_mode(self):
        A=np.diag([-1.,-1e6]);u=np.ones(2);h=.001
        got=a.step(A,a.operators(A,h),u,lambda x:np.zeros(2))
        np.testing.assert_allclose(got,[np.exp(-h),0.],atol=1e-12,rtol=0.)
    def test_oscillator_and_nonlinear_refinement(self):
        A=np.array([[0.,1.],[-100.,0.]]);u=np.array([1.,0.]);h=.01
        got=a.step(A,a.operators(A,h),u,lambda x:np.zeros(2))
        np.testing.assert_allclose(got,[np.cos(.1),-10*np.sin(.1)],atol=1e-12)
        errors=[]
        for h in (.1,.05,.025):
            A=np.zeros((1,1));ops=a.operators(A,h);u=np.array([1.])
            for _ in range(round(.5/h)):u=a.step(A,ops,u,lambda x:-x*x)
            errors.append(abs(u[0]-1/1.5))
        self.assertGreater(errors[0]/errors[1],3.);self.assertGreater(errors[1]/errors[2],3.)


if __name__=='__main__':unittest.main()
