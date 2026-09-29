import copy,unittest
from unittest.mock import patch
from scripts import n09_retrieval_comparison as q


class Tests(unittest.TestCase):
    def fixture(self):
        r={k:True for k in ('completed','energy_passed','sources_unchanged','campaign_sources_unchanged','development_passed')}
        r.update(duration_s=.02,accepted_end_s=.02,uniform_samples=[dict(time_s=i*.01,outputs={'current_A':1.}) for i in range(3)],
            sources={'physics':'hash'},campaign_sources={'campaign':'hash'},input={'cable':{'cells':4,'ea_N':250000.}},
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

    def test_nonfinite_scalar_inside_history_and_schema_drift_rejected(self):
        for value in (float('nan'),float('inf'),True,'1'):
            r=self.fixture();r['uniform_samples'][1]['outputs']['current_A']=value
            with self.assertRaises(ValueError):q.complete(r)
        r=self.fixture();r['uniform_samples'][1]['outputs']['extra']=0.
        with self.assertRaises(ValueError):q.complete(r)

    def test_declared_frame_translation_is_undone_without_aligning_motion(self):
        a=self.fixture();a['report']={'world_translation_m':[.2,-.3,.4]}
        a['uniform_samples'][0]['outputs'].update(person_position_0=.5,carrier_position_1=.6,hook_position_2=.7,person_velocity_0=2.)
        original=copy.deepcopy(a);b=q.assembly_frame(a)
        self.assertEqual(a,original)
        self.assertAlmostEqual(b['uniform_samples'][0]['outputs']['person_position_0'],.3)
        self.assertAlmostEqual(b['uniform_samples'][0]['outputs']['carrier_position_1'],.9)
        self.assertAlmostEqual(b['uniform_samples'][0]['outputs']['hook_position_2'],.3)
        self.assertEqual(b['uniform_samples'][0]['outputs']['person_velocity_0'],2.)
        for bad in ([0.,0.],[float('nan'),0.,0.],[True,0.,0.]):
            a['report']['world_translation_m']=bad
            with self.assertRaises(ValueError):q.assembly_frame(a)

    @patch.object(q,'compare',return_value={'passed':True})
    def test_changed_physics_or_sources_are_not_refinements(self,_):
        for defect in ('sources','campaign_sources','stiffness'):
            a=self.fixture();b=copy.deepcopy(a)
            if defect=='stiffness':b['input']['cable']['ea_N']*=2
            else:b[defect]={}
            with self.assertRaises(ValueError,msg=defect):q.assess(a,b)
        b=copy.deepcopy(a);b['input']['cable']['cells']=8
        self.assertTrue(q.assess(a,b)['passed'])
        r=self.fixture();r['uniform_samples'][1]['time_s']=float('nan')
        # Nonfinite clocks must not slip through comparisons against NaN.
        with self.assertRaises(ValueError):q.complete(r)


if __name__=='__main__':unittest.main()
