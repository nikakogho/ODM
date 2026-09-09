import unittest
from simulation.scripts.run_e01_reduced_baseline import compare

class E01ComparisonTests(unittest.TestCase):
    def row(self,x=0.,t=800.): return dict(final_com_m=[x,0.,0.],maximum_tension_n=t)
    def test_identity_and_declared_boundaries(self):
        self.assertTrue(compare(self.row(),self.row(.002,802.))['passed'])
    def test_position_or_load_failure_not_hidden(self):
        self.assertFalse(compare(self.row(),self.row(.00201))['passed'])
        self.assertFalse(compare(self.row(),self.row(t=802.01))['passed'])
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError): compare(self.row(),self.row(float('nan')))
