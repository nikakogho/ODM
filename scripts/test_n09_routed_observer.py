import unittest,copy
from types import SimpleNamespace as N
from unittest.mock import patch
import numpy as np
from work import n09_routed_retrieval_campaign as campaign


class Tests(unittest.TestCase):
    def test_hold_accumulator_clock_and_original_diagnostics(self):
        m=N(mechanical=N(size=16));d=N(time=5.8,q=tuple(np.zeros(16)),v=tuple([0.]*8+[.003,.004,0.]+[0.]*5));s=N(drive=d)
        samples=[];hold={'speed':0.};seen={}
        def advance(m,e,s,duration,**kwargs):
            seen.update(kwargs);self.assertEqual(kwargs['diagnostics'](d)['energy'],1.)
            return s,dict(method='BDF')
        with patch.object(campaign,'measurements',return_value={}):
            end,row=campaign.observer(advance,samples,hold)(m,None,s,.02,isolated=True,diagnostics=lambda d:{'energy':1.})
        self.assertAlmostEqual(hold['speed'],.005);self.assertEqual(row['method'],'Radau');self.assertEqual(row['adapter_requested_method'],'BDF')
        np.testing.assert_allclose(seen['sample_times'],[.01,.02],atol=1e-14);self.assertEqual(len(samples),1)

    def test_comparison_checks_vectors_and_complete_clocks(self):
        prefixes=['person_position','carrier_position','hook_position','person_velocity','carrier_velocity','hook_velocity','receiver_force','guide_force','strap0_force','strap1_force']
        values={prefix+'_'+str(j):0. for prefix in prefixes for j in range(3)}
        values.update({k:0. for k in ('current_A','paid_length_m','paid_rate_m_s','guide_angle_rad','guide_surface_speed_m_s')})
        A={'uniform_samples':[{'time_s':0.,'outputs':values}]};B=copy.deepcopy(A)
        self.assertTrue(campaign.compare(A,B)['passed'])
        A['uniform_samples'][0]['outputs']['guide_force_0']=100.;B['uniform_samples'][0]['outputs']['guide_force_1']=100.
        self.assertFalse(campaign.compare(A,B)['checks']['guide_force']['passed'])
        B['uniform_samples'][0]['time_s']=.01
        with self.assertRaises(ValueError):campaign.compare(A,B)


if __name__=='__main__':unittest.main()
