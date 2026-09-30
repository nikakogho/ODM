import unittest
import numpy as np
from work import n11_member_clearance as audit


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.old=audit.run();cls.new=audit.run(rail_halfspan=.27,rear_offset=.24,package_widen=.20)

    def test_retains_old_failure_and_clears_nonincident_proxies(self):
        self.assertEqual(len(self.old['nonincident_overlaps']),6)
        self.assertTrue(self.new['nonincident_capsule_screen_passed'])
        self.assertEqual(self.new['frame']['unintended_clearance_hits'],[])
        self.assertGreater(self.new['unresolved_incident_pairs'],0)
        self.assertFalse(self.new['manufactured_clearance_qualified'])

    def test_standoffs_are_owned_and_apply_all_loads(self):
        frame=self.new['frame'];standoffs=[x for x in frame['members'] if x['name'].endswith('_standoff')]
        self.assertEqual(len(standoffs),8);self.assertTrue(all(x['mass_kg']>0 for x in standoffs))
        self.assertGreater(frame['added_member_mass_kg'],self.old['frame']['added_member_mass_kg'])
        forces=np.sum(list(frame['nodal_loads'].values()),axis=0)
        np.testing.assert_allclose(forces[:3],[0.,-(122+frame['added_member_mass_kg'])*9.81,0.],atol=1e-8)
        self.assertLess(frame['beam_results'][0]['maximum_free_dof_residual'],1e-7)

    def test_body_relative_eye_geometry_and_strap_lengths_are_preserved(self):
        oldbody=np.array(self.old['input']['person']['center_assembly_m']);newbody=np.array(self.new['input']['person']['center_assembly_m'])
        for a,b in zip(self.old['statics']['branches'],self.new['statics']['branches']):
            np.testing.assert_allclose(np.array(a['eye'])-oldbody,np.array(b['eye'])-newbody,atol=1e-12,rtol=0)
            np.testing.assert_allclose(np.array(a['anchor'])-oldbody,np.array(b['anchor'])-newbody,atol=1e-12,rtol=0)
            self.assertAlmostEqual(a['rest_m'],b['rest_m'],places=12)

    def test_invalid_clearance_radius_rejected(self):
        for value in (-1.,float('nan')):
            with self.assertRaises(ValueError):audit.run(strap_halfwidth=value)


if __name__=='__main__':unittest.main()
