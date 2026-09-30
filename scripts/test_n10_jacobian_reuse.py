import unittest
from types import SimpleNamespace
import numpy as np
from scipy.integrate import solve_ivp
from work.n10_jacobian_reuse import Cache


class Tests(unittest.TestCase):
    def test_only_first_request_can_reuse_and_no_matrix_aliasing(self):
        c=Cache();seen=[]
        def solver(fun,span,y,**kw):
            a=kw['jac'](0.,y);seen.append(a.copy());a[:]=999.
            seen.append(kw['jac'](.1,y).copy())
            return SimpleNamespace(success=True,t_events=[])
        def jac(t,y):return np.eye(2)*(1+t)
        c.solve(solver,'a',None,(0.,1.),np.zeros(2),method='Radau',jac=jac)
        c.solve(solver,'a',None,(0.,1.),np.zeros(2),method='Radau',jac=jac)
        self.assertEqual(c.counts(),dict(fresh=3,reused=1,invalidated=1))
        np.testing.assert_array_equal(seen[2],np.eye(2)*1.1)
        np.testing.assert_array_equal(seen[3],np.eye(2)*1.1)
        c.solve(solver,'b',None,(0.,1.),np.zeros(2),method='Radau',jac=jac)
        self.assertEqual(c.reused,1)

    def test_event_failure_exception_and_invalid_input_clear_or_reject(self):
        c=Cache();kw=dict(method='Radau',jac=lambda t,y:np.eye(2))
        def run(success,events):
            def solver(fun,span,y,**kw):
                kw['jac'](0.,y)
                return SimpleNamespace(success=success,t_events=events)
            return solver
        for result in (run(False,[]),run(True,[np.array([.1])])):
            c.solve(result,'a',None,(0.,1.),np.zeros(2),**kw)
            self.assertIsNone(c.matrix)
        def broken(*a,**kw):raise RuntimeError('test')
        with self.assertRaises(RuntimeError):c.solve(broken,'a',None,(0.,1.),np.zeros(2),**kw)
        self.assertIsNone(c.matrix)
        for args in (dict(method='BDF',jac=kw['jac']),dict(method='Radau',jac=np.eye(2))):
            with self.assertRaises(ValueError):c.solve(run(True,[]),'a',None,(0.,1.),np.zeros(2),**args)

    def test_actual_stiff_oscillator_matches_analytic_and_fresh_intervals(self):
        A=np.array([[0.,1.],[-2500.,-100.]])
        c=Cache();normal=np.array([1.,0.]);warm=normal.copy()
        for _ in range(10):
            kw=dict(method='Radau',jac=lambda t,y:A,rtol=1e-9,atol=1e-11,max_step=.001)
            normal=solve_ivp(lambda t,y:A@y,(0.,.01),normal,**kw).y[:,-1]
            warm=c.solve(solve_ivp,'constant',lambda t,y:A@y,(0.,.01),warm,**kw).y[:,-1]
        expected=np.array([6*np.exp(-5),-250*np.exp(-5)])
        np.testing.assert_allclose(normal,expected,atol=1e-10,rtol=1e-9)
        np.testing.assert_allclose(warm,normal,atol=1e-12,rtol=1e-12)
        self.assertEqual(c.reused,9)


if __name__=='__main__':unittest.main()
