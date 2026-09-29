import copy,unittest
from work.n09_continue_direct_campaign import combine


class Tests(unittest.TestCase):
    def fixture(self):
        old=dict(sources={'x':'hash'},input={},model={},environment={},initial_state={'time':0},final_state={'time':1,'heat':2.},
            frames=[{'time_s':0},{'time_s':1}],uniform_samples=[{'time_s':0},{'time_s':1}],intervals=[{'a':1}],peaks={'energy_error_J':1e-9,'load':4.},
            sources_unchanged=True,accepted_end_s=1.,events=[{'event':'old'}],wall_s=3.,peak_isolated_person_speed_m_s=.001,energy_gate_J=1e-6)
        new={**copy.deepcopy(old), 'frames':[{'time_s':1},{'time_s':2}], 'uniform_samples':[{'time_s':1},{'time_s':2}], 'intervals':[{'a':2}],
            'events':[{'event':'old'},{'event':'new'}], 'peaks':{'energy_error_J':2e-9,'load':3.}, 'wall_s':4.,'accepted_end_s':2.,'peak_isolated_person_speed_m_s':.002}
        return old,new

    def test_exact_join_and_no_duplicate_boundary(self):
        old,new=self.fixture();saved=copy.deepcopy(old);r=combine(old,new,old['final_state'])
        self.assertEqual([s['time_s'] for s in r['uniform_samples']],[0,1,2]);self.assertEqual(len(r['intervals']),2)
        self.assertEqual(r['peaks']['load'],4.);self.assertEqual(r['peaks']['energy_error_J'],2e-9);self.assertEqual(r['wall_s'],7.)
        self.assertEqual(old,saved);self.assertEqual(r['events'],new['events']);self.assertTrue(r['energy_passed'])

    def test_changed_source_clock_origin_or_heat_reject(self):
        for defect in ('sources','clock','origin_heat','frame','events'):
            old,new=self.fixture();origin=copy.deepcopy(old['final_state'])
            if defect=='sources':new['sources']={}
            elif defect=='clock':old['accepted_end_s']=.9
            elif defect=='origin_heat':origin['heat']=0.
            elif defect=='frame':new['frames'][0]['changed']=True
            else:new['events']=[]
            with self.assertRaises(ValueError):combine(old,new,origin)

    def test_prior_peak_failure_cannot_be_erased(self):
        old,new=self.fixture();old['peaks']['energy_error_J']=1.
        self.assertFalse(combine(old,new,old['final_state'])['energy_passed'])


if __name__=='__main__':unittest.main()
