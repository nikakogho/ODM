import copy,unittest
from unittest.mock import patch
from scripts import n09_wave_comparison as wave


class Tests(unittest.TestCase):
    def fixture(self):
        return dict(completed=True,numerically_reached_outcome=True,energy_passed=True,sources_unchanged=True,outcome='horizon',sources={'physics':'x'},
            protocol=dict(initial_speed_m_s=1.,duration_s=.4,contact_cells=16,ea_N=250000.,error_scale='brake-guide-v1',sources={'physics':'x'}),
            peaks=dict(carrier_velocity_1=.1,paid_rate_m_s=0.),slack_observed=False,retaut_observed=False)

    def test_partial_failed_energy_and_source_drift_reject(self):
        for key in ('completed','numerically_reached_outcome','energy_passed','sources_unchanged'):
            r=self.fixture();r[key]=False
            with self.assertRaises(ValueError):wave.mapped(r)
        r=self.fixture();r['outcome']='brake_capacity'
        with self.assertRaises(ValueError):wave.mapped(r)
        r=self.fixture();r['protocol']['sources']={}
        with self.assertRaises(ValueError):wave.mapped(r)

    @patch.object(wave.comparison,'assess',return_value={'passed':True})
    def test_outcome_flags_and_input_change_not_erased(self,_):
        a=self.fixture();b=copy.deepcopy(a);self.assertTrue(wave.assess(a,b)['passed'])
        b['slack_observed']=True;self.assertFalse(wave.assess(a,b)['passed'])
        for key,value in [('initial_speed_m_s',2.),('ea_N',810000.),('duration_s',.5),('error_scale','uniform')]:
            b=copy.deepcopy(a);b['protocol'][key]=value
            with self.assertRaises(ValueError):wave.assess(a,b)


if __name__=='__main__':unittest.main()
