import copy,json,unittest
from scripts import n04_model as a
from work import n10_current_package_mission as p


class ReductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=json.loads(p.decision.PACKAGE.read_bytes());cls.geometry=json.loads(p.decision.GEOMETRY.read_bytes())
        cls.c,_,cls.contract=p.prepare(cls.doc,cls.geometry)

    def test_mass_and_original_inventory_remain(self):
        self.assertEqual(self.c['input']['package'],self.doc)
        self.assertAlmostEqual(self.contract['model_report']['total_mass_kg'],186.74300191040862)
        self.assertEqual(self.c['input']['person'],self.geometry['person'])
        self.assertEqual(self.c['input']['straps'],self.geometry['straps'])

    def test_old_guard_still_rejects_implicit_snapshot(self):
        c=copy.deepcopy(self.c['input']);del c['inventory_reduction']
        with self.assertRaisesRegex(ValueError,'variable-mass'):a.build(c)

    def test_cannot_enable_air_dynamics_under_sealed_reduction(self):
        for key in ('caliper_bank','pneumatic','valves','single_layer','swivel'):
            c=copy.deepcopy(self.c['input']);c[key]={}
            with self.assertRaisesRegex(ValueError,'coexist'):a.build(c)

    def test_changed_inventory_requires_new_contract(self):
        c=copy.deepcopy(self.c['input']);c['package']['components'][0]['mass_kg']+=.01
        with self.assertRaisesRegex(ValueError,'unchanged whole package'):a.build(c)

    def test_cannot_upgrade_claim_or_cells(self):
        c=copy.deepcopy(self.c['input']);c['inventory_reduction']['claim']='physical-pass'
        with self.assertRaisesRegex(ValueError,'diagnostic reduction'):a.build(c)
        c=copy.deepcopy(self.c['input']);c['cable']['cells']=2
        with self.assertRaisesRegex(ValueError,'coexist'):a.build(c)
