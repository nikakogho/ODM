from copy import deepcopy
import unittest
from scripts.compare_material_runs import compare


class ComparisonTests(unittest.TestCase):
    def report(self):
        return dict(frames=[dict(time=1.,paid=3.,nodes=[[3.,0.,0.]],tension=100.)],
                    max_energy_error=1e-6,sources_unchanged=True,capture_time=.4,
                    controller_state=dict(hold_time=None),completed=True)

    def test_identical_passes_but_not_unachieved_hold(self):
        a=self.report();self.assertTrue(compare(a,a)['passed'])
        self.assertFalse(compare(a,a,True)['passed'])

    def test_each_physical_limit_can_fail(self):
        for key,value in (('paid',3.003),('tension',103.)):
            a=self.report();b=deepcopy(a);b['frames'][0][key]=value
            self.assertFalse(compare(a,b)['passed'])
        a=self.report();b=deepcopy(a);b['frames'][0]['nodes']=[[3.,.003,0.]]
        self.assertFalse(compare(a,b)['passed'])
        b=deepcopy(a);b['capture_time']+=.0002;self.assertFalse(compare(a,b)['passed'])

    def test_nonfinite_and_unfinished_runs_cannot_pass(self):
        for key,value in (('completed',False),('sources_unchanged',False),('max_energy_error',float('nan'))):
            a=self.report();b=deepcopy(a);b[key]=value
            self.assertFalse(compare(a,b)['passed'])
        a=self.report();a['frames'][0]['time']=float('nan')
        with self.assertRaises(ValueError):compare(a,a)

    def test_different_absolute_endpoint_is_rejected(self):
        a=self.report();b=deepcopy(a);b['frames'][0]['time']=2.
        with self.assertRaises(ValueError):compare(a,b)


if __name__=='__main__':unittest.main()
