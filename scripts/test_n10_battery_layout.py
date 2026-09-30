import copy,json,unittest
from work import n10_battery_layout as b


class BatteryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads(b.decision.PACKAGE.read_bytes());cls.human=json.loads(b.decision.GEOMETRY.read_bytes())['person']

    def test_old_body_intersection_is_detected(self):
        old=next(x for x in self.doc['components'] if x['name']=='battery')
        row=b.screen(self.doc,self.human,old['center_m'])
        self.assertFalse(row['passed']);self.assertLess(row['failed_pairs']['person'],0.)

    def test_choice_keeps_every_mass_and_person_fixed(self):
        original=copy.deepcopy(self.doc);human=copy.deepcopy(self.human)
        doc,result=b.candidate(self.doc,self.human)
        self.assertEqual(original,self.doc);self.assertEqual(human,self.human)
        self.assertTrue(result['chosen']['passed'])
        self.assertGreaterEqual(result['chosen']['minimum_projection_clearance_m'],.01)
        for a,c in zip(doc['components'],self.doc['components']):
            self.assertEqual(a['mass_kg'],c['mass_kg'])
            if a['name']!='battery':self.assertEqual(a,c)
