import copy,unittest
from dataclasses import replace
from scripts import articulated_scenario_inputs as inputs,test_articulated_model_inputs as model_fixture


class ScenarioInputTests(unittest.TestCase):
    def fixture(self):
        m,model=model_fixture.InputTests().document();state=inputs.drive.initial(m);receiver=inputs.capture.Receiver();commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False),dict(time=.02,request=-10.,clutch_capacity=1.,brake_capacity=0.,isolated=True)]
        provenance={key:dict(status='assumed',source='Synthetic fixture') for key in ('initial_state','receiver','commands')}
        return inputs.document(model,receiver,state,commands,.04,.0001,provenance)

    def test_complete_initial_pose_and_command_roundtrip(self):
        doc=self.fixture();m,r,s,restored=inputs.parse(inputs.common.canonical(doc).encode());self.assertEqual(inputs.common.canonical(restored),inputs.common.canonical(doc));self.assertEqual(s.hybrid.drive.time,0.);self.assertEqual(r.capacity,doc['receiver']['capacity'])
        changed=copy.deepcopy(doc);changed['initial_state']['q']=list(changed['initial_state']['q']);changed['initial_state']['q'][0]+=.1
        _,_,other,_=inputs.parse(inputs.common.canonical(changed).encode());self.assertAlmostEqual(other.hybrid.drive.q[0]-s.hybrid.drive.q[0],.1)

    def test_missing_state_bad_schedule_and_units_cannot_be_hidden(self):
        for mutate in (lambda d:d['initial_state'].pop('q'),lambda d:d['initial_state'].update(time=.1),lambda d:d['commands'][1].update(time=-1.),lambda d:d.update(outer_dt=1.),lambda d:d['provenance'].pop('receiver'),lambda d:d['receiver'].update(aperture=-.1)):
            doc=self.fixture();mutate(doc)
            with self.assertRaises(ValueError):inputs.parse(inputs.common.canonical(doc).encode())


if __name__=='__main__':unittest.main()
