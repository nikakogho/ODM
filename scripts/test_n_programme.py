import copy,json,unittest
from scripts.n_programme import CONFIG,validate,mapping


class Tests(unittest.TestCase):
    def setUp(self):self.c=json.loads(CONFIG.read_text())
    def test_valid_and_immutable(self):
        before=copy.deepcopy(self.c);validate(self.c);self.assertEqual(before,self.c)
    def test_complete_r_coverage(self):self.assertEqual(len(mapping()),22)
    def test_fixed_constraints(self):
        self.c['fixed']['maximum_person_mass_kg']=100
        with self.assertRaises(ValueError):validate(self.c)
    def test_no_external_claim(self):
        self.c['external_claims']['hardware_ready']=True
        with self.assertRaises(ValueError):validate(self.c)
    def test_duplicate_scenario(self):
        self.c['scenarios'][1]['id']='S01'
        with self.assertRaises(ValueError):validate(self.c)
    def test_missing_support(self):
        self.c['scenarios'][0]['support']=''
        with self.assertRaises(ValueError):validate(self.c)
    def test_missing_evidence(self):
        self.c['capabilities'][0]['entry']='missing.py'
        with self.assertRaises(ValueError):validate(self.c)
    def test_infinite_budget(self):
        self.c['acceptance']['position_absolute_m']=float('inf')
        with self.assertRaises(ValueError):validate(self.c)
