import unittest
import numpy as np
from simulation.scripts.r1303_cable_field_audit import compare_fields


class CableFieldAuditTests(unittest.TestCase):
    def fixture(self,n):
        u=np.linspace(0,1,n); initial=np.column_stack((u,np.zeros(n),np.zeros(n)))
        q=np.column_stack((np.zeros(n),.1*u,.2*u))
        return initial+q,2*q,initial,np.diff(u)

    def test_linear_fields_match_across_meshes(self):
        result=compare_fields(*self.fixture(5),*self.fixture(9))
        self.assertTrue(result['passed'])
        self.assertLess(result['errors']['displacement']['relative_error'],1e-14)

    def test_union_grid_detects_fine_only_oscillation(self):
        fine=list(self.fixture(9)); fine[0]=fine[0].copy(); fine[0][1,1]+=.1
        self.assertFalse(compare_fields(*self.fixture(5),*fine)['passed'])
        fine[0][1,1]=float('nan')
        with self.assertRaises(ValueError): compare_fields(*self.fixture(5),*fine)
