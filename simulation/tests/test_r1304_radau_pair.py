import copy
import unittest
from simulation.scripts.r1304_radau_pair import compare
from simulation.tests import test_r1303_radau_audit as fixtures


class RadauPairTests(unittest.TestCase):
    def test_identity_does_not_claim_window(self):
        r,f=fixtures.RadauAuditTests().inputs()
        out=compare(r,r,f,f,8,.005,.005)
        self.assertTrue(out['all_listed_final_fields_exact']); self.assertFalse(out['qualified_window'])
        self.assertTrue(out['local_fields']['passed'])

    def test_failed_guard_replay_missing_and_changed_physics_rejected(self):
        r,f=fixtures.RadauAuditTests().inputs()
        for mutate in (lambda q:q.update(sources_unchanged=False),lambda q:q['rows'][0].update(restart_exact=False),
                       lambda q:q['rows'].pop(0),lambda q:q['physical_parameters'].update(ea_N=1.)):
            q=copy.deepcopy(r); mutate(q)
            with self.assertRaises(ValueError): compare(r,q,f,f,8,.005,.005)

    def test_prefix_comparison_is_explicit_not_acceptance(self):
        r,f=fixtures.RadauAuditTests().inputs()
        for row in r['rows']: row['forcing_duration']=.02
        out=compare(r,r,f,f,8,.005,.005)
        self.assertFalse(out['qualified_window']); self.assertNotEqual(out['duration'],out['forcing_duration'])

    def test_different_duration_rejected(self):
        r,f=fixtures.RadauAuditTests().inputs(); q=copy.deepcopy(r); q['rows'][0]['forcing_duration']=.02
        with self.assertRaises(ValueError): compare(r,q,f,f,8,.005,.005)
