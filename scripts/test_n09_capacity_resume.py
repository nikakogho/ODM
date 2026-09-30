import copy
import unittest
from work.n09_capacity_resume import combine


def fixture():
    state=lambda t:dict(modes=[2,0],drive=dict(time=t,q=[t],v=[0.]))
    sample=lambda t:dict(time_s=t,q=[t],v=[0.])
    prefix=dict(input={},model={},environment={},sources={'same':'hash'},tolerance=1e-7,energy_gate_J=.001,
        final_state=state(.02),initial_state=state(0.),events=[],sources_unchanged=True,energy_passed=True,
        uniform_samples=[sample(t) for t in (0.,.01,.02)],accepted_end_s=.02,peaks={'energy_error_J':1e-7,'load':5.},
        states=[state(0.),state(.02)],intervals=[{}],wall_s=600.,failure='retained timeout')
    suffix={**copy.deepcopy(prefix),'initial_state':state(.02),'final_state':state(.04),'accepted_end_s':.04,
        'uniform_samples':[sample(t) for t in (.02,.03,.04)],'states':[state(.02),state(.04)],
        'peaks':{'energy_error_J':2e-7,'load':6.},'wall_s':100.,'failure':None,'completed':True}
    return prefix,suffix


class Tests(unittest.TestCase):
    def test_exact_join_and_conservative_whole_energy(self):
        a,b=fixture();b['initial_state']['drive']['q']=tuple(b['initial_state']['drive']['q'])
        r=combine(a,b);self.assertEqual(len(r['uniform_samples']),5);self.assertEqual(len(r['states']),3)
        self.assertEqual(r['initial_state'],a['initial_state']);self.assertAlmostEqual(r['peaks']['energy_error_J'],3e-7)
        self.assertEqual(r['wall_s'],700.);self.assertTrue(r['energy_passed']);self.assertEqual(r['retained_original_failure'],'retained timeout')

    def test_pending_state_source_clock_and_heat_cannot_be_hidden(self):
        a,b=fixture()
        for key,value in [('tolerance',1e-6),('sources',{'different':'hash'}),('energy_passed',False)]:
            c=copy.deepcopy(b);c[key]=value
            with self.assertRaises(ValueError):combine(a,c)
        c=copy.deepcopy(b);c['initial_state']['drive']['q'][0]+=.001
        with self.assertRaises(ValueError):combine(a,c)
        c=copy.deepcopy(b);c['uniform_samples'].pop()
        with self.assertRaises(ValueError):combine(a,c)
        c=copy.deepcopy(a);c['events']=[{'event':'capacity'}]
        with self.assertRaises(ValueError):combine(c,b)
        c=copy.deepcopy(b);c['peaks']['energy_error_J']=.00099995
        self.assertFalse(combine(a,c)['energy_passed'])


if __name__=='__main__':unittest.main()
