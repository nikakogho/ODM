import copy,json,unittest
from pathlib import Path
from scripts import startup_preload as runner,startup_session as session


class StartupSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=json.loads(Path('work/r24-motion-handover-v2/case-0.json').read_text())
        cls.first=runner.run(cls.source,pause_after_steps=2)
        cls.text=json.dumps(cls.first['session'])

    def altered(self,key,value):
        doc=copy.deepcopy(self.first['session']);doc['payload']['supervisor'][key]=value
        doc['sha256']=session.contract.digest(doc['payload']);return json.dumps(doc)

    def test_short_actual_restart_matches_every_retained_field(self):
        whole=runner.run(self.source,pause_after_steps=5)
        split=runner.run(resume=self.text,pause_after_steps=3)
        self.assertEqual(whole['session'],split['session'])
        self.assertEqual(whole['trace'],self.first['trace']+split['trace'])
        self.assertLess(split['max_energy_error'],1e-6)

    def test_bad_pause_and_policy_change_rejected(self):
        for count in (0,True,1.5,16001):
            with self.assertRaises(ValueError):runner.run(resume=self.text,pause_after_steps=count)
        for kwargs in (dict(dt_scale=.5),dict(current_limit=20.)):
            with self.assertRaises(ValueError):runner.run(resume=self.text,**kwargs)
        with self.assertRaises(ValueError):runner.run(self.source,resume=self.text)

    def test_rehashed_phase_timer_and_history_corruption_rejected(self):
        q=self.first['session']['payload']['supervisor']
        for key,value in [('phase','motor_hold'),('quiet_since',q['start']),('hold_end',q['end']),('steps',99),('dt',True),('end',q['end']+.1),('initial_physical',[1.]),('release_time',q['start']),('current_limit',121.)]:
            with self.assertRaises(ValueError,msg=key):session.unpack(self.altered(key,value))

    def test_digest_and_source_drift_rejected(self):
        doc=copy.deepcopy(self.first['session']);doc['sha256']='0'*64
        with self.assertRaises(ValueError):session.unpack(json.dumps(doc))
        doc=copy.deepcopy(self.first['session']);doc['payload']['sources'][next(iter(doc['payload']['sources']))]='0'*64
        doc['sha256']=session.contract.digest(doc['payload'])
        with self.assertRaises(ValueError):session.unpack(json.dumps(doc))

    def test_strict_json_and_schema(self):
        for text in ('{"x":NaN}','{"a":1,"a":2}',{},'x'*8388609):
            with self.assertRaises((ValueError,TypeError)):session.unpack(text)
        doc=copy.deepcopy(self.first['session']);del doc['payload']['supervisor']['quiet_since'];doc['sha256']=session.contract.digest(doc['payload'])
        with self.assertRaises(ValueError):session.unpack(json.dumps(doc))


if __name__=='__main__':unittest.main()
