import unittest,copy
from scripts import assess_supported_release as check


class AssessmentTests(unittest.TestCase):
    def rows(self):
        initial=dict(q=[0.]*7,v=[0.]*7,circuit=[0.]*10,brake_heat=0.);end=copy.deepcopy(initial);end['q'][6]=.1;end['brake_heat']=1.
        a=dict(completed_horizon=True,sources_unchanged=True,model={},environment={},initial_state={'drive':initial},duration=.02,source_manifest={'x':'hash'},energy_reference=0.,outer_dt=.0001,capacity=10.,max_energy_error=0.,final_state={'drive':end,'events':[]});b=copy.deepcopy(a);b['outer_dt']/=2;c=copy.deepcopy(a);c['capacity']=100.;c['final_state']['drive']=copy.deepcopy(initial);return a,b,c

    def test_failure_and_changed_inputs_are_not_accepted(self):
        a,b,c=self.rows();self.assertTrue(check.compare(a,b,c)['passed']);b['final_state']['drive']['v'][0]=.1;self.assertFalse(check.compare(a,b,c)['passed'])
        a,b,c=self.rows();c['final_state']['drive']['q'][0]=.1;self.assertFalse(check.compare(a,b,c)['passed'])
        a,b,c=self.rows();b['sources_unchanged']=False
        with self.assertRaises(ValueError):check.compare(a,b,c)


if __name__=='__main__':unittest.main()
