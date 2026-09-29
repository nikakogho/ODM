import json,tempfile,unittest
from pathlib import Path
from scripts import n07_replay as replay,n06_launch as launch


class Tests(unittest.TestCase):
    def test_export_retains_actual_person_current_support_and_outcome(self):
        config=launch.reference();m,env,s,_,_=launch.initial(config)
        row=dict(time=0.,q=s.drive.q,v=s.drive.v,circuit=s.drive.circuit,phase='loaded',energy_error_J=0.,loads=launch.loads(m,launch.Environment(env,config,dict(phase='loaded',launched=False)),s.drive),person_travel_m=0.,person_speed_m_s=0.)
        report=dict(numerical_mission_pass=False,scope='test failure stays failed')
        with tempfile.TemporaryDirectory() as root:
            source=Path(root)/'trace';source.mkdir()
            for key,value in (('launch-config',config),('summary',report),('frames',[row])):(source/(key+'.json')).write_text(json.dumps(value))
            data=replay.export({'failure':source},Path(root)/'viewer');case=data['cases']['failure'];f=case['frames'][0]
            self.assertEqual(f['travel_m'],0.);self.assertEqual(f['current_A'],s.drive.circuit[0]);self.assertIsNone(f['support_N'])
            self.assertFalse(case['result']['numerical_pass']);self.assertIn('not meet',case['result']['error'])
            self.assertEqual(f['poses']['person']['center'],list(s.drive.q[m.mechanical.size-8:m.mechanical.size-5]))


if __name__=='__main__':unittest.main()
