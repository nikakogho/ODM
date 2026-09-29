import copy,unittest
from unittest.mock import patch
from scripts import n09_retrieval_comparison as q


class Tests(unittest.TestCase):
    def fixture(self):
        r={k:True for k in ('completed','energy_passed','sources_unchanged','campaign_sources_unchanged','development_passed')}
        r.update(duration_s=.02,accepted_end_s=.02,uniform_samples=[dict(time_s=i*.01) for i in range(3)],
            events=[dict(event='brake_zero_slip',time_s=.012),dict(event='drive_isolated',time_s=.019)],
            peaks={k:1. for k in ('guide_force_norm_N','receiver_force_norm_N','current_A','person_speed_m_s',
                'carrier_speed_m_s','material_rate_m_s','guide_surface_speed_m_s')})
        return r

    @patch.object(q,'compare',return_value={'passed':True})
    def test_event_time_sequence_and_peak_are_independent_gates(self,_):
        a=self.fixture();b=copy.deepcopy(a);self.assertTrue(q.assess(a,b)['passed'])
        b['events'][0]['time_s']+=.0002;self.assertFalse(q.assess(a,b)['passed'])
        b=copy.deepcopy(a);b['events'].reverse();self.assertFalse(q.assess(a,b)['event_sequence_passed'])
        b=copy.deepcopy(a);b['peaks']['guide_force_norm_N']=5.;self.assertFalse(q.assess(a,b)['passed'])

    def test_incomplete_stale_missing_clock_and_nonfinite_reject(self):
        for key in ('completed','energy_passed','sources_unchanged','campaign_sources_unchanged','development_passed'):
            r=self.fixture();r[key]=False
            with self.assertRaises(ValueError):q.complete(r)
        r=self.fixture();r['uniform_samples'].pop(1)
        with self.assertRaises(ValueError):q.complete(r)
        r=self.fixture();r['uniform_samples'][1]['time_s']=float('nan')
        # Nonfinite clocks must not slip through comparisons against NaN.
        with self.assertRaises(ValueError):q.complete(r)


if __name__=='__main__':unittest.main()
