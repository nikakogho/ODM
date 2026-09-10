import copy,unittest
from scripts.assess_articulated_receiver_campaign import compare


class AssessmentTests(unittest.TestCase):
    def pair(self):
        row=dict(completed=True,sources_unchanged=True,sources={'x':'hash'},model={},receiver={},schedule=[],case='capture',energy_reference=1.,dt=.0001,max_energy_error=0.,final_state=dict(hybrid=dict(drive=dict(time=.04,q=[0.],v=[0.],circuit=[0.])),events=[dict(kind='capture',time=.004)]))
        fine=copy.deepcopy(row);fine['dt']/=2;return row,fine

    def test_rejects_incomplete_mismatch_and_missing_halving(self):
        for key,value in (('completed',False),('sources_unchanged',False),('sources',{}),('receiver',{'capacity':2}),('dt',.0001)):
            a,b=self.pair();b[key]=value
            with self.assertRaises(ValueError):compare(a,b)

    def test_failed_numerical_or_event_gate_cannot_pass(self):
        a,b=self.pair();self.assertTrue(compare(a,b)['passed'])
        for key in ('q','v','circuit'):
            a,b=self.pair();b['final_state']['hybrid']['drive'][key]=[.1];self.assertFalse(compare(a,b)['passed'])
        a,b=self.pair();b['final_state']['events'][0]['kind']='miss';self.assertFalse(compare(a,b)['passed'])
        a,b=self.pair();b['max_energy_error']=1e-4;self.assertFalse(compare(a,b)['passed'])


if __name__=='__main__':unittest.main()
