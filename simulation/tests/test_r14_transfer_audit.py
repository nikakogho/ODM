from copy import deepcopy
import unittest
from simulation.scripts.audit_r14_transfer import compare

def rows():
    a=dict(sources_unchanged=True,numerical_gate=True,transferred=True,state=dict(x=3.,paid=2.9,drive_work=1.,clutch_heat=1.,tail_heat=1.,tick=100),peak_tension_n=100.,capture_time_s=.2,parameters=dict(dt=.001,other=1),source_manifest=dict(model='abc'))
    b=deepcopy(a);b['parameters']['dt']=.0002;b['state']['tick']=500
    return a,b

class AuditTests(unittest.TestCase):
    def test_expected_pass(self): self.assertTrue(compare(*rows())['passed'])
    def test_no_self_comparison(self):
        a,b=rows();self.assertFalse(compare(a,a)['passed'])
    def test_numerical_failure_not_hidden(self):
        a,b=rows();b['numerical_gate']=False;self.assertFalse(compare(a,b)['passed'])
    def test_changed_design_rejected(self):
        a,b=rows();b['parameters']['other']=2;self.assertFalse(compare(a,b)['passed'])
    def test_changed_source_rejected(self):
        a,b=rows();b['source_manifest']['model']='def';self.assertFalse(compare(a,b)['passed'])
    def test_shortened_run_rejected(self):
        a,b=rows();b['state']['tick']=400;self.assertFalse(compare(a,b)['passed'])
    def test_position_and_peak_and_time_limits(self):
        for key in ('x','paid','peak_tension_n','capture_time_s'):
            a,b=rows()
            if key in b['state']: b['state'][key]+=.003
            else:b[key]+=3.
            with self.subTest(key=key):self.assertFalse(compare(a,b)['passed'])

if __name__=='__main__':unittest.main()
