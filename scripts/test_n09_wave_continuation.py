import copy,json,tempfile,unittest
from pathlib import Path
from scripts.n09_wave_continuation import combine,retain_then_combine


class Continuation(unittest.TestCase):
    def fixtures(self):
        origin={'drive':{'time':.020000000000000004,'q':[2.],'v':[3.],'circuit':[4.]},'modes':[2,0]}
        old=dict(final_state=origin,accepted_end_s=origin['drive']['time'],sources={},input={},model={},environment={},initial_state={},protocol={},
                 sources_unchanged=True,events=[],uniform_samples=[dict(time_s=t,q=[1.],v=[3.]) for t in (0.,.01,.02)],intervals=[1],peaks={'energy_error_J':0.},wall_s=1.)
        new={**old,'final_state':{'drive':{'time':.03}},'accepted_end_s':.03,'uniform_samples':[dict(time_s=origin['drive']['time'],q=[2.],v=[3.]),dict(time_s=.03,q=[5.],v=[3.])],
             'intervals':[2],'energy_gate_J':1.,'wall_s':2.}
        return old,new,origin

    def test_dense_observation_is_not_restart_state(self):
        old,new,origin=self.fixtures();r=combine(old,new,origin)
        self.assertEqual([x['time_s'] for x in r['uniform_samples']],[0.,.01,.02,.03]);self.assertEqual(r['uniform_samples'][2]['q'],[1.])
        self.assertEqual(r['continuation_origin_state'],origin);self.assertEqual(r['wall_s'],3.)

    def test_full_state_not_just_position_is_checked(self):
        old,new,origin=self.fixtures();origin=copy.deepcopy(origin);origin['drive']['circuit'][0]+=1
        with self.assertRaisesRegex(ValueError,'complete restart'):combine(old,new,origin)

    def test_missing_duplicate_and_wrong_start_rejected(self):
        for defect in ('missing','duplicate','start','state'):
            old,new,origin=self.fixtures()
            if defect=='missing':new['uniform_samples'].pop()
            if defect=='duplicate':new['uniform_samples'].append(new['uniform_samples'][-1])
            if defect=='start':new['uniform_samples'][0]['time_s']=.02
            if defect=='state':new['uniform_samples'][0]['q']=[99.]
            with self.subTest(defect=defect),self.assertRaises(ValueError):combine(old,new,origin)

    def test_raw_retained_before_failed_reporting(self):
        old,new,origin=self.fixtures();new['uniform_samples'].pop()
        with tempfile.TemporaryDirectory() as name:
            out=Path(name)
            with self.assertRaises(ValueError):retain_then_combine(old,new,origin,out)
            self.assertEqual(json.loads((out/'continuation-raw.json').read_text()),new)
