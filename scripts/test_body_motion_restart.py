import copy
import json
import hashlib
from pathlib import Path
import unittest
from dataclasses import replace
from unittest.mock import patch
from scripts import body_retrieval_reference as motion, body_motion_restart as restart


class MotionRestartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.whole=motion.run(duration=.0012)
        cls.first=motion.run(duration=.0012,pause_at=.0004)
        cls.text=restart.contract.canonical(cls.first['session'])

    def signed(self,doc):
        doc['sha256']=restart.contract.digest(doc['payload'])
        return restart.contract.canonical(doc)

    def test_actual_nonlinear_split_restart_is_exact(self):
        resumed=motion.run(duration=.0012,resume=self.text)
        self.assertEqual(resumed['checkpoint'],self.whole['checkpoint'])
        self.assertEqual(resumed['session'],self.whole['session'])
        self.assertEqual(self.first['trace']+resumed['trace'],self.whole['trace'])
        self.assertLess(resumed['max_energy_error'],1e-6)

    def test_repeated_serialized_restart_is_exact(self):
        second=motion.run(duration=.0012,pause_at=.0008,resume=self.text)
        final=motion.run(duration=.0012,resume=json.dumps(second['session']))
        self.assertEqual(final['session'],self.whole['session'])

    def test_snapshot_is_not_mutated_by_resume(self):
        saved=copy.deepcopy(self.first)
        motion.run(duration=.0012,resume=self.text)
        self.assertEqual(self.first,saved)

    def test_corrupt_digest_rejected(self):
        doc=copy.deepcopy(self.first['session']);doc['payload']['policy']['support']+=1
        with self.assertRaises(ValueError):restart.unpack(json.dumps(doc))

    def test_unknown_fields_and_sources_rejected_even_if_resigned(self):
        for edit in ('extra','source','schema'):
            doc=copy.deepcopy(self.first['session']);p=doc['payload']
            if edit=='extra':p['extra']=1
            elif edit=='source':p['sources'][next(iter(p['sources']))]='0'*64
            else:p['schema']='future'
            with self.assertRaises(ValueError):restart.unpack(self.signed(doc))

    def test_incomplete_and_invalid_policy_rejected(self):
        changes=[('dt',True),('dt',0),('duration',.0001),('stop_at',.1),('gain',[0,0,0]),('support',0),('parameters',{})]
        for key,value in changes:
            doc=copy.deepcopy(self.first['session']);doc['payload']['policy'][key]=value
            with self.assertRaises(ValueError,msg=key):restart.unpack(self.signed(doc))

    def test_clock_grid_disagreement_rejected(self):
        doc=copy.deepcopy(self.first['session']);doc['payload']['policy']['dt']=.0001
        with self.assertRaises(ValueError):restart.unpack(self.signed(doc))

    def test_numerics_and_profile_cannot_be_changed_on_resume(self):
        for kwargs in (dict(duration=.002),dict(duration=.0012,dt=.0001),dict(duration=.0012,tolerance=1e-10)):
            with self.assertRaises(ValueError):motion.run(resume=self.text,**kwargs)

    def test_pause_must_be_future_and_on_grid(self):
        for t in (.0001,.0004,.0007,float('nan'),True):
            with self.assertRaises(ValueError):motion.run(duration=.0012,pause_at=t,resume=self.text)

    def test_finished_session_cannot_replay(self):
        with self.assertRaises(ValueError):motion.run(duration=.0012,resume=restart.contract.canonical(self.whole['session']))

    def test_strict_json_boundary(self):
        for text in ('{"payload":{},"payload":{}}','{"x":NaN}',{},'x'*8388609):
            with self.assertRaises((ValueError,TypeError)):restart.unpack(text)

    def test_partial_final_tick_restart(self):
        whole=motion.run(duration=.0005)
        first=motion.run(duration=.0005,pause_at=.0002)
        final=motion.run(duration=.0005,resume=json.dumps(first['session']))
        self.assertEqual(final['session'],whole['session'])

    def test_supervisory_phase_boundaries_with_explicit_stub_not_physics(self):
        # Separately tests policy scheduling at acceleration/coast/deceleration
        # boundaries. A constant-state stub is NOT a physical campaign result.
        def clock_only(model,state,duration,**kwargs):
            return replace(state,time=state.time+duration),{}
        with patch.object(motion.checkpoint.hybrid,'advance',side_effect=clock_only):
            whole=motion.run(duration=.5002,stop_at=.3)
            source=None;joined=[]
            for boundary in (.2,.3,.5,.5002):
                part=motion.run(duration=.5002,stop_at=.3,pause_at=boundary,resume=source)
                joined+=part['trace'];source=json.dumps(part['session'])
            self.assertEqual(part['session'],whole['session'])
            self.assertEqual(joined,whole['trace'])

    def test_motion_campaigns_seal_transitive_restart_sources(self):
        from scripts import run_body_retrieval_campaign as moving,run_stopping_retrieval_campaign as stopping
        required=restart.sources()
        for module in (moving,stopping):
            manifest=module.source_manifest()
            self.assertTrue(required.items()<=manifest.items())
            self.assertEqual(manifest[str(Path(module.__file__).resolve())],hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest())


if __name__=='__main__':unittest.main()
