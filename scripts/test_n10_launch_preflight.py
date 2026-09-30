import json,unittest
from work import n10_warmed_launch as w
from work import n10_current_package_mission as inputs


class PreflightTests(unittest.TestCase):
    def test_original_battery_overlap_rejected(self):
        doc=json.loads(inputs.decision.PACKAGE.read_bytes());g=json.loads(inputs.decision.GEOMETRY.read_bytes())
        c,_,_=inputs.prepare(doc,g);r=w.preflight(c)
        self.assertFalse(r['passed'])
        self.assertEqual([x['component'] for x in r['body_review']['overlaps']],['battery'])

    def test_relocation_preserves_body_and_clears_proxy(self):
        doc=json.loads(inputs.decision.PACKAGE.read_bytes());g=json.loads(inputs.decision.GEOMETRY.read_bytes())
        battery=next(r for r in doc['components'] if r['name']=='battery');battery['center_m']=[0.,.3,0.]
        c,_,_=inputs.prepare(doc,g);r=w.preflight(c)
        self.assertTrue(r['passed']);self.assertEqual(c['input']['person'],g['person'])
        self.assertEqual(c['input']['straps'],g['straps'])
