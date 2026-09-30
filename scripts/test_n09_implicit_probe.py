import unittest
import numpy as np
from work.n09_swivel_implicit_probe import step,A


class Tests(unittest.TestCase):
    def test_linear_radau_stability_function(self):
        for z in (-.01,-1.,-1e3,-1e8):
            y,row=step(lambda x:z*x,lambda x:np.array([[z]]),np.array([1.]),1.,np.array([1e-6]))
            expected=(1+z/3)/(1-2*z/3+z*z/6)
            self.assertAlmostEqual(y[0],expected,delta=1e-12)
    def test_nonlinear_third_order_convergence(self):
        errors=[]
        for h in (.1,.05,.025):
            y=np.array([1.])
            for k in range(round(1/h)):y,_=step(lambda x:-x*x,lambda x:np.array([[-2*x[0]]]),y,h,np.array([1e-13]))
            errors.append(abs(y[0]-.5))
        self.assertGreater(errors[0]/errors[1],6.);self.assertGreater(errors[1]/errors[2],6.)
    def test_heat_owned_in_nonlinear_stages(self):
        def rhs(x):return np.array([-3*x[0],6*x[0]*x[0]])
        def jac(x):return np.array([[-3.,0.],[12*x[0],0.]])
        errors=[]
        for h in (.01,.005):
            y=np.array([1.,0.])
            for k in range(round(.1/h)):y,_=step(rhs,jac,y,h,np.full(2,1e-12))
            errors.append(abs(y[0]**2+y[1]-1.));self.assertGreaterEqual(y[1],0.)
        self.assertLess(errors[1],errors[0]/6.)
    def test_reject_nonfinite_and_bad_scales(self):
        with self.assertRaises(ValueError):step(lambda x:x,lambda x:np.eye(1),np.ones(1),0.,np.ones(1))
        with self.assertRaises(RuntimeError):step(lambda x:x*np.nan,lambda x:np.eye(1),np.ones(1),1.,np.ones(1))


if __name__=='__main__':unittest.main()
