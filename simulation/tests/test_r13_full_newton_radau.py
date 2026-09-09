import time
import unittest
import numpy as np
from scipy import sparse
from scipy.integrate import solve_ivp
from simulation.scripts.r13_full_newton_radau import A,C,collocation
from simulation.scripts.r13_radau_rotor import Model


class FullNewtonTests(unittest.TestCase):
    def stats(self): return dict(nlu=0,newton_iterations=0)

    def test_tableau_and_stiff_linear_stages(self):
        np.testing.assert_allclose(A.sum(axis=1),C,atol=3e-16)
        for rate in (-1.,-1e3,-1e8):
            y=np.array([1.]); h=.001
            result=collocation(lambda t,y:rate*y,lambda t,y:sparse.csc_matrix([[rate]]),y,0.,h,np.ones(1)*1e-5,self.stats())
            expected=np.linalg.solve(np.eye(3)-h*rate*A,np.ones(3))
            np.testing.assert_allclose(result[:,0],expected,atol=1e-13,rtol=1e-11)

    def test_nonlinear_stage_jacobians_against_independent_reference(self):
        rhs=lambda t,y:-1e3*y**3
        jac=lambda t,y:sparse.csc_matrix([[-3e3*y[0]**2]])
        y=np.array([1.]); h=.0001
        coarse=collocation(rhs,jac,y,0.,h,np.ones(1)*1e-7,self.stats())[-1]
        half=collocation(rhs,jac,y,0.,h/2,np.ones(1)*1e-7,self.stats())[-1]
        fine=collocation(rhs,jac,half,h/2,h/2,np.ones(1)*1e-7,self.stats())[-1]
        exact=1/np.sqrt(1+2e3*h)
        self.assertLess(abs(fine[0]-exact),abs(coarse[0]-exact)/10)
        reference=solve_ivp(rhs,(0.,h),y,method='Radau',rtol=1e-11,atol=1e-13).y[0,-1]
        self.assertLess(abs(fine[0]-reference),1e-8)

    def test_free_rotor_energy_and_exact_macro_restart(self):
        x=np.array([[2.,0.,0.],[2.,0.,1.]]); model=Model(np.ones(1),np.ones(2),pinned=(0,1)); y=np.r_[x.ravel(),np.zeros(10)]
        original=y.copy(); torque=lambda t:.1
        first,_=model.step(y,0.,.001,torque,full_newton=True)
        final,_=model.step(first,.001,.001,torque,full_newton=True)
        restart,_=model.step(first.copy(),.001,.001,torque,full_newton=True)
        np.testing.assert_array_equal(y,original); np.testing.assert_array_equal(final,restart)
        self.assertAlmostEqual(final[13],.1,places=12)
        self.assertLess(abs(model.energy(final)-final[-1]-model.energy(y)),1e-12)

    def test_deadline_and_failure_preserve_input(self):
        x=np.array([[2.,0.,0.],[2.,0.,1.]]); model=Model(np.ones(1),np.ones(2)); y=np.r_[x.ravel(),np.zeros(10)]; original=y.copy()
        with self.assertRaises(TimeoutError): model.step(y,0.,.001,lambda t:0.,full_newton=True,deadline=time.perf_counter()-1)
        np.testing.assert_array_equal(y,original)
        with self.assertRaises(RuntimeError): collocation(lambda t,y:y,lambda t,y:sparse.eye(1),np.ones(1),0.,.1,np.ones(1),self.stats(),max_iterations=0)

    def test_progress_is_observational(self):
        x=np.array([[2.,0.,0.],[2.,0.,1.]]); model=Model(np.ones(1),np.ones(2)); y=np.r_[x.ravel(),np.zeros(10)]
        for full in (False,True):
            events=[]
            expected,_=model.step(y,0.,.001,lambda t:.1,full_newton=full)
            observed,_=model.step(y,0.,.001,lambda t:.1,full_newton=full,progress=events.append)
            np.testing.assert_array_equal(expected,observed); self.assertTrue(events)
            self.assertTrue(all(isinstance(v,(float,int,np.floating)) for event in events for v in event.values()))

    def test_banded_full_stage_physical_root_agrees(self):
        from simulation.tests import test_r13_continuous_rotor_contact as fixtures
        model,y=fixtures.ContinuousRotorTests().fixture(); scale=np.full(len(y),1e-6)
        fun=lambda t,state:model.rhs(t,state,lambda time:.1)
        jac=lambda t,state:model.jac(t,state,lambda time:.1)
        a=collocation(fun,jac,y,0.,1e-7,scale,self.stats())
        b=collocation(fun,jac,y,0.,1e-7,scale,self.stats(),banded=True)
        np.testing.assert_allclose(a,b,rtol=1e-9,atol=1e-12)


if __name__=='__main__': unittest.main()
