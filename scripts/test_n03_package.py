import copy,unittest
from scripts.n03_package import reference,audit,rescreen


class Tests(unittest.TestCase):
    def test_mass_ownership(self):
        r=audit(reference());self.assertAlmostEqual(sum(r['owner_mass_kg'].values()),r['total_installed_kg'])
        self.assertAlmostEqual(r['owner_mass_kg']['variable_rope'],.6);self.assertAlmostEqual(r['owner_mass_kg']['projectile'],1.6)
    def test_edit_recomputes(self):
        d=reference();r=audit(d);d['components'][0]['mass_kg']+=1
        self.assertAlmostEqual(audit(d)['total_installed_kg'],r['total_installed_kg']+1)
        self.assertNotEqual(audit(d)['center_m'],r['center_m'])
    def test_reflection(self):
        d=reference();r=audit(d)
        for c in d['components']:c['center_m'][0]*=-1
        reflected=audit(d)
        self.assertAlmostEqual(reflected['center_m'][0],-r['center_m'][0])
    def test_duplicate_rejected(self):
        d=reference();d['components'].append(copy.deepcopy(d['components'][0]))
        with self.assertRaises(ValueError):audit(d)
    def test_nonphysical_mass_rejected(self):
        d=reference();d['components'][0]['mass_kg']=-1
        with self.assertRaises(ValueError):audit(d)
    def test_no_fake_package_approval(self):
        r=audit(reference());self.assertFalse(r['package_ready']);self.assertGreater(len(r['unpriced_components']),0)
    def test_proxy_clearances(self):self.assertTrue(audit(reference())['proxy_clearances_pass'])
    def test_recomputed_screen_mass(self):
        d=reference();m=audit(d)['total_installed_kg']
        for row in rescreen(d):self.assertAlmostEqual(row['equipment_mass_kg'],m)
