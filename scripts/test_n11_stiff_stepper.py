import json,unittest
import numpy as np
from work.n11_stiff_stepper import Stepper


class Linear:
    def __init__(self,A):self.A=np.array(A)
    def rhs(self,t,y):return self.A@y


class Tests(unittest.TestCase):
    def test_stability_function_including_stiff_limit(self):
        g=1-1/np.sqrt(2)
        for z in (-.001,-1.,-1e3,-1e6):
            step=Stepper(Linear([[z]]),np.array([[z]]),1.)
            value,_=step.advance(np.ones(1));expected=(1+(1-2*g)*z)/(1-g*z)**2
            self.assertAlmostEqual(value[0],expected,places=12)
        self.assertLess(abs(value[0]),1e-5)

    def test_second_order_against_exponential(self):
        errors=[]
        for h in (.1,.05,.025):
            step=Stepper(Linear([[-1.]]),np.array([[-1.]]),h);y=np.ones(1)
            for _ in range(round(1/h)):y,_=step.advance(y)
            errors.append(abs(y[0]-np.exp(-1)))
        self.assertTrue(3.8<errors[0]/errors[1]<4.2)
        self.assertTrue(3.8<errors[1]/errors[2]<4.2)

    def test_nonfinite_never_accepted(self):
        step=Stepper(Linear([[1.]]),np.eye(1),.1)
        with self.assertRaises(RuntimeError):step.advance(np.array([np.nan]))
        class Broken:
            def rhs(self,t,y):return np.full_like(y,np.inf)
        with self.assertRaises(RuntimeError):Stepper(Broken(),np.zeros((1,1)),.1).advance(np.ones(1))

    def test_nonlinear_restart_and_convergence(self):
        class Cubic:
            def rhs(self,t,y):return -y**3
        errors=[]
        for h in (.02,.01):
            step=Stepper(Cubic(),np.array([[-3.]]),h);y=np.ones(1)
            for j in range(round(1/h)):
                if j==round(.5/h):saved=np.array(json.loads(json.dumps(y.tolist())))
                y,_=step.advance(y)
            again=Stepper(Cubic(),np.array([[-3.]]),h)
            for j in range(round(.5/h)):saved,_=again.advance(saved)
            np.testing.assert_array_equal(saved,y);errors.append(abs(y[0]-1/np.sqrt(3)))
        self.assertGreater(errors[0]/errors[1],3.8)


if __name__=='__main__':unittest.main()
