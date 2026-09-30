import copy,unittest
from scripts.n03_package import reference,audit,rescreen,derived,inertia_bounds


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
    def test_stale_geometry_rejected_and_rederived(self):
        d=reference();old=d['drum']['hardware_spin_inertia_kg_m2'];d['drum']['barrel_wall_m']*=2
        with self.assertRaises(ValueError):audit(d)
        d=derived(d);audit(d);self.assertGreater(d['drum']['hardware_spin_inertia_kg_m2'],old)
    def test_impossible_geometry_rejected(self):
        d=reference();d['drum']['barrel_wall_m']=1
        with self.assertRaises(ValueError):derived(d)
    def test_finite_geometry_required(self):
        d=reference();d['drum']['width_m']=float('nan')
        with self.assertRaises(ValueError):derived(d)
    def test_inertia_bound_includes_box_corners(self):
        bounds=inertia_bounds(reference());output=[r for r in bounds if r['spins_during_launch']]
        self.assertEqual(len(output),2)
        for r in output:self.assertAlmostEqual(r['spin_inertia_interval_kg_m2'][1],.75*(.05**2+.05**2))
    def test_nonzero_interface_inertia_changes_launch_decision(self):
        rows=rescreen(reference());low,high=rows[:2]
        self.assertGreater(max(r['launch_state_kinetic_J'] for r in high['samples']),max(r['launch_state_kinetic_J'] for r in low['samples']))
        self.assertFalse(high['checks']['launch_energy'])
