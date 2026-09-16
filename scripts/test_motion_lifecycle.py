import copy,json,unittest
from pathlib import Path
from scripts import motion_lifecycle as life,body_retrieval_reference as motion,body_motion_restart as restart,artifact_json


class LifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.first=life.begin(steps=2);cls.text=json.dumps(cls.first['snapshot'])

    def resign(self,doc):
        doc['sha256']=life.contract.digest(doc['payload']);return json.dumps(doc)

    def test_actual_motion_chunk_restart_and_window_exact(self):
        whole=life.begin(steps=6);part=life.advance(self.text,steps=4)
        self.assertEqual(whole['snapshot'],part['snapshot']);self.assertEqual(whole['trace'],self.first['trace']+part['trace'])

    def test_window_endpoint_history_corruption_rejected(self):
        for field,value in [('time',99.),('body_vertical_speed',.9),('payout_speed',.9)]:
            doc=copy.deepcopy(self.first['snapshot']);doc['payload']['window'][-1][field]=value
            with self.assertRaises(ValueError):life.unpack(self.resign(doc))
        for history in ([],self.first['snapshot']['payload']['window']*2):
            doc=copy.deepcopy(self.first['snapshot']);doc['payload']['window']=history
            with self.assertRaises(ValueError):life.unpack(self.resign(doc))

    def test_parent_phase_and_configuration_cannot_disagree(self):
        for key,value in [('phase','complete'),('cycle',2),('maximum',-1.),('child',{})]:
            doc=copy.deepcopy(self.first['snapshot']);doc['payload'][key]=value
            with self.assertRaises(ValueError):life.unpack(self.resign(doc))
        doc=copy.deepcopy(self.first['snapshot']);doc['payload']['config']['dt']=.0001
        with self.assertRaises(ValueError):life.unpack(self.resign(doc))

    def test_json_integrity_and_sources(self):
        for text in ('{"x":NaN}','{"x":1,"x":2}',{},'x'*16777217):
            with self.assertRaises((ValueError,TypeError)):life.unpack(text)
        doc=copy.deepcopy(self.first['snapshot']);doc['sha256']='0'*64
        with self.assertRaises(ValueError):life.unpack(json.dumps(doc))
        doc=copy.deepcopy(self.first['snapshot']);doc['payload']['sources'][next(iter(doc['payload']['sources']))]='0'*64
        with self.assertRaises(ValueError):life.unpack(self.resign(doc))

    def test_invalid_settings_rejected(self):
        for kw in (dict(cycles=True),dict(cycles=3),dict(dt=.001),dict(duration=.2),dict(stop_at=.6),dict(observation_mode='fake'),dict(phase_step_scale=0.)):
            with self.assertRaises(ValueError):life.begin(**kw)
        for n in (0,True,1.5,9001):
            with self.assertRaises(ValueError):life.advance(self.text,steps=n)

    def test_nonzero_origin_from_actual_motor_supported_endpoint(self):
        old=json.loads(Path('work/r24-startup-preload-v1/1.0-120.0.json').read_text())['result']['checkpoint']
        m,s,e,commands,_,_=motion.checkpoint.unpack(artifact_json.dumps(old))
        whole=motion.begin_from_checkpoint(old,pause_at=.0008)
        first=motion.begin_from_checkpoint(old,pause_at=.0004)
        part=motion.run(duration=.7,stop_at=.3,resume=json.dumps(first['session']),pause_at=.0008)
        self.assertEqual(whole['session'],part['session'])
        self.assertEqual(first['initial_physical'],s.physical)
        q=first['session']['payload']['policy']
        self.assertEqual(q['origin_time'],s.time);self.assertEqual(q['origin_paid'],s.physical[6]);self.assertEqual(q['origin_height'],s.physical[1]);self.assertEqual(q['initial_commands'],len(commands))
        self.assertEqual(motion.checkpoint.unpack(artifact_json.dumps(whole['checkpoint']))[2],e)
        self.assertLess(abs(whole['trace'][-1]['reference_height']-s.physical[1]),1e-6)
        self.assertLess(whole['max_energy_error'],1e-6)

    def test_phase_origin_and_prior_history_validation(self):
        doc=copy.deepcopy(self.first['snapshot']['payload']['child'])
        for key,value in [('origin_time',.1),('origin_paid',0.),('origin_height',float('nan')),('initial_commands',True)]:
            bad=copy.deepcopy(doc);bad['payload']['policy'][key]=value
            with self.assertRaises(ValueError):
                bad['sha256']=life.contract.digest(bad['payload']);restart.unpack(json.dumps(bad))


if __name__=='__main__':unittest.main()
