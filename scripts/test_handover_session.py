import copy,json,unittest
from pathlib import Path
from scripts import motion_brake_handover as runner,handover_session as session,event_policy_handoff


def source():
    doc=json.loads(Path('work/r24-stopping-retrieval-v1/0.0002-1e-08.json').read_text())
    physical,record=event_policy_handoff.transition(doc['checkpoint'])
    return {**doc,'checkpoint':physical},record


class HandoverSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source,_=source();cls.first=runner.run(cls.source,pause_after_steps=1);cls.text=json.dumps(cls.first['session'])

    def altered(self,key,value):
        doc=copy.deepcopy(self.first['session']);doc['payload']['supervisor'][key]=value;doc['sha256']=session.contract.digest(doc['payload']);return json.dumps(doc)

    def test_actual_first_brake_step_and_subsequent_unload_restart_exact(self):
        whole=runner.run(self.source,pause_after_steps=4)
        part=runner.run(resume=self.text,pause_after_steps=3)
        self.assertEqual(whole['session'],part['session']);self.assertEqual(whole['trace'],self.first['trace']+part['trace'])
        self.assertLess(part['max_energy_error'],1e-6)

    def test_missing_observation_path_preserves_no_sample_guard(self):
        whole=runner.run(self.source,pause_after_steps=4,observation_mode='missing')
        first=runner.run(self.source,pause_after_steps=2,observation_mode='missing')
        part=runner.run(resume=json.dumps(first['session']),pause_after_steps=2,observation_mode='missing')
        self.assertEqual(whole['session'],part['session'])
        q=part['session']['payload']['supervisor'];self.assertIsNone(q['guard']['last_sample']);self.assertIsNone(q['guard']['quiet_since']);self.assertIsNone(q['release_time'])

    def test_resume_policy_and_pause_validation(self):
        for kw in (dict(dt_scale=.5),dict(observation_mode='missing'),dict(source=self.source)):
            with self.assertRaises(ValueError):runner.run(resume=self.text,**kw)
        for count in (0,True,1.5,9901):
            with self.assertRaises(ValueError):runner.run(resume=self.text,pause_after_steps=count)
        with self.assertRaises(ValueError):runner.run(self.source,observation_mode='invented')

    def test_rehashed_clock_phase_and_guard_corruption_rejected(self):
        q=self.first['session']['payload']['supervisor']
        mutations=[('phase','brake_hold'),('release_time',q['unload_start']),('hold_end',q['unload_start']+.02),('dt',q['dt']/2),('steps',99),('guard',{'time':q['unload_start'],'quiet_since':None,'last_sample':None}),('initial_physical',[]),('current0',0.)]
        for key,value in mutations:
            with self.assertRaises(ValueError,msg=key):session.unpack(self.altered(key,value))

    def test_integrity_sources_and_strict_json(self):
        for text in ('{"x":NaN}','{"x":1,"x":2}',{},'x'*8388609):
            with self.assertRaises((ValueError,TypeError)):session.unpack(text)
        doc=copy.deepcopy(self.first['session']);doc['sha256']='0'*64
        with self.assertRaises(ValueError):session.unpack(json.dumps(doc))
        doc=copy.deepcopy(self.first['session']);doc['payload']['sources'][next(iter(doc['payload']['sources']))]='0'*64;doc['sha256']=session.contract.digest(doc['payload'])
        with self.assertRaises(ValueError):session.unpack(json.dumps(doc))


if __name__=='__main__':unittest.main()
