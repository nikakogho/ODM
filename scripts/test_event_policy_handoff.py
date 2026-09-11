import copy,json,unittest
from pathlib import Path
from scripts import event_policy_handoff as h,artifact_json


class EventPolicyHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.source=json.loads(Path('work/r24-stopping-retrieval-v1/0.0002-1e-08.json').read_text())['checkpoint']

    def resign(self,doc):
        doc['sha256']=h.cp.base.base.base.contract.digest(doc['payload']);return doc

    def test_historical_outer_stays_rejected_but_validated_inner_is_unchanged(self):
        with self.assertRaises(ValueError):h.cp.unpack(artifact_json.dumps(self.source))
        new,record=h.transition(self.source)
        canonical=h.cp.base.base.base.contract.canonical
        self.assertEqual(canonical(new['payload']['interval']),canonical(self.source['payload']['interval']));self.assertTrue(record['inner_checkpoint_unchanged'])
        h.cp.unpack(artifact_json.dumps(new))

    def test_current_policy_needs_no_transition(self):
        new,_=h.transition(self.source);again,record=h.transition(new)
        self.assertEqual(again,new);self.assertEqual(record['kind'],'unchanged-current-policy')

    def test_other_physics_source_drift_and_unknown_policy_rejected(self):
        for key in self.source['payload']['sources']:
            doc=copy.deepcopy(self.source);doc['payload']['sources'][key]='0'*64
            with self.assertRaises(ValueError):h.transition(self.resign(doc))

    def test_corrupted_outer_and_inner_are_rejected(self):
        doc=copy.deepcopy(self.source);doc['sha256']='0'*64
        with self.assertRaises(ValueError):h.transition(doc)
        doc=copy.deepcopy(self.source);doc['payload']['interval']['sha256']='0'*64
        with self.assertRaises(ValueError):h.transition(self.resign(doc))

    def test_actual_brake_entry_witness_now_advances_and_accounts(self):
        new,_=h.transition(self.source);m,s,e,commands,numerics,etol=h.cp.unpack(artifact_json.dumps(new));command={k:v for k,v in commands[-1].items() if k!='time'};command['brake_capacity']=150.
        end,report=h.cp.hybrid.advance(m,s,.001,**command,**numerics,event_tolerance=etol)
        self.assertAlmostEqual(end.time,.701);self.assertEqual(end.modes,(0,0));self.assertLess(abs(report['energy_error']),1e-6);self.assertGreaterEqual(len(report['bridges']),1)


if __name__=='__main__':unittest.main()
