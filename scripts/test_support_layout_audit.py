import unittest
import numpy as np
from scripts import support_layout_audit as audit


def sample():
    n=84;y=np.zeros(n+20);end=y.copy();end[n+1]=.03
    return dict(cells=8,initial=y.tolist(),probe_passed=True,samples=[dict(time=(i+1)*.02,physical=end.tolist(),speeds=dict(person=0.,equipment=0.,terminal=0.,payout=0.)) for i in range(75)])


class Tests(unittest.TestCase):
    def test_complete(self):self.assertTrue(audit.inspect(sample())['passed'])
    def test_prefix_corruption(self):
        for key in ('speed','heat','clock'):
            data=sample()
            if key=='speed':data['samples'][2]['speeds']['equipment']=1.
            if key=='heat':data['samples'][2]['physical'][-1]=1.
            if key=='clock':data['samples'][2]['time']=.05
            with self.assertRaises(ValueError):audit.inspect(data)
    def test_stationary_or_parent_failure(self):
        data=sample();data['probe_passed']=False;self.assertFalse(audit.inspect(data)['passed'])
        data=sample();data['initial']=data['samples'][0]['physical'];self.assertFalse(audit.inspect(data)['passed'])


if __name__=='__main__':unittest.main()
