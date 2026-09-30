import copy
import unittest
from work import n09_capacity_campaign as campaign


def fixture():
    names=['person_position','carrier_position','hook_position','person_velocity',
        'carrier_velocity','hook_velocity','receiver_force','guide_force','strap0_force','strap1_force']
    outputs={name+'_'+str(j):0. for name in names for j in range(3)}
    outputs.update({k:0. for k in ('current_A','paid_length_m','paid_rate_m_s','guide_angle_rad','guide_surface_speed_m_s')})
    return dict(completed=True,energy_passed=True,sources_unchanged=True,
        input={},model={},environment={},initial_state={},sources={'same':'hash'},
        uniform_samples=[dict(time_s=i*.01,outputs=outputs.copy()) for i in range(41)],
        events=[dict(event='brake_capacity',time_s=.346),dict(event='brake_zero_slip',time_s=.372)],
        peaks=dict(guide_force_norm_N=100.,receiver_force_norm_N=200.,material_speed_m_s=.1))


class Tests(unittest.TestCase):
    def test_identical_complete_case_passes(self):
        a=fixture();self.assertTrue(campaign.comparison(a,copy.deepcopy(a))['passed'])

    def test_missing_failing_or_different_cases_rejected(self):
        a=fixture()
        for key in ('completed','energy_passed','sources_unchanged'):
            b=copy.deepcopy(a);b[key]=False
            with self.assertRaises(ValueError):campaign.comparison(a,b)
        for key in ('input','model','environment','initial_state','sources'):
            b=copy.deepcopy(a);b[key]={'different':1}
            with self.assertRaises(ValueError):campaign.comparison(a,b)
        b=copy.deepcopy(a);b['uniform_samples'].pop()
        with self.assertRaises(ValueError):campaign.comparison(a,b)

    def test_events_peaks_and_vector_outputs_are_required(self):
        a=fixture()
        b=copy.deepcopy(a);b['events'][0]['time_s']+=.001
        self.assertFalse(campaign.comparison(a,b)['passed'])
        b=copy.deepcopy(a);b['events'].pop()
        self.assertFalse(campaign.comparison(a,b)['passed'])
        b=copy.deepcopy(a);b['peaks']['guide_force_norm_N']+=3.
        self.assertFalse(campaign.comparison(a,b)['passed'])
        b=copy.deepcopy(a);b['uniform_samples'][20]['outputs']['receiver_force_1']=5.
        self.assertFalse(campaign.comparison(a,b)['passed'])


if __name__=='__main__':unittest.main()
