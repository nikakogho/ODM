import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
from simulation.scripts.r13_monolithic_jacobian import NewtonFailure, solve


class NewtonFailureTests(unittest.TestCase):
    def test_warm_failure_retries_cold_without_changing_certificate(self):
        from simulation.scripts.r13_monolithic_coulomb import step
        from simulation.scripts import r13_monolithic_jacobian as j
        from simulation.tests.test_r13_monolithic_coulomb import MonolithicCoulombTests
        model,x,v=MonolithicCoulombTests().fixture(); original=j.solve; starts=[]
        def fail_once(fun,initial,*args,**kwargs):
            starts.append(initial.copy())
            if len(starts)==1: raise NewtonFailure('synthetic warm rejection',initial,fun(initial),0)
            return original(fun,initial,*args,**kwargs)
        with patch.object(j,'solve',side_effect=fail_once):
            result=step(model,x,v,0.,0.,.01,torque=1.,solver='banded',impulse_guess=np.ones((1,3)))
        self.assertEqual(len(starts),2)
        self.assertTrue(np.any(starts[0][6:12]!=0))
        np.testing.assert_array_equal(starts[1][6:12],0.)
        self.assertLessEqual(result.residual_m_s,1e-9)
        self.assertEqual(len(result.rejected_root_attempts),1)

    def test_witness_is_owned_and_not_a_solution(self):
        z=np.arange(16,dtype=float); residual=np.ones(16)
        error=NewtonFailure('failure',z,residual,3,z,0.1)
        z[:]=0.; residual[:]=0.
        self.assertEqual(error.witness['iterate'][-1],15.)
        self.assertEqual(error.witness['residual_norm'],4.)
        self.assertEqual(error.witness['iteration'],3)
        self.assertIsInstance(error,RuntimeError)

    def test_failed_search_retains_actual_iterate_and_linear_defect(self):
        # Deliberately inconsistent derivative of a constant residual; no root.
        initial=np.zeros(16)
        with patch('simulation.scripts.r13_monolithic_jacobian.jacobian',return_value=sparse.eye(16,format='csc')):
            with self.assertRaises(NewtonFailure) as caught:
                solve(lambda z:np.ones(16),initial,np.zeros((2,3)),1.,np.ones(1),1.,1.,1.,np.ones(2),1e-9)
        witness=caught.exception.witness
        np.testing.assert_array_equal(witness['iterate'],initial)
        np.testing.assert_array_equal(witness['correction'],-np.ones(16))
        self.assertEqual(witness['linear_residual'],0.)
        self.assertEqual(witness['maximum_residual'],1.)
