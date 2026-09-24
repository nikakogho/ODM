import copy,unittest
import numpy as np
from scripts.compare_resolved_cable_campaign import compare


class Tests(unittest.TestCase):
    def fixture(self):
        return dict(cells=2,kind='in-plane',gates={'completion':True},sample_times_s=np.linspace(0,1,201).tolist(),sample_states=np.zeros((201,18)).tolist(),crossing_events=[])
    def test_identical(self):
        a=self.fixture();self.assertTrue(compare(a,a)['passed'])
    def test_velocity_failure_not_hidden_by_positions(self):
        a=self.fixture();b=copy.deepcopy(a);b['sample_states'][100][9]=.001
        self.assertFalse(compare(a,b)['passed'])
    def test_invalid_clock_and_incomplete_refused(self):
        a=self.fixture();b=copy.deepcopy(a);b['gates']['completion']=False
        with self.assertRaises(ValueError):compare(a,b)
        b=copy.deepcopy(a);b['sample_times_s'][1]=0.
        with self.assertRaises(ValueError):compare(b,b)
    def test_missing_transition_identity_refused(self):
        a=self.fixture();a['kind']='release'
        with self.assertRaises(ValueError):compare(a,a)
