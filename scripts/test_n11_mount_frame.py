import unittest
import numpy as np
from work import n11_mount_frame_screen as frame


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=frame.build()

    def test_members_are_owned_once_and_weight_is_applied(self):
        r=self.r;mass=sum(x['mass_kg'] for x in r['members']);length=sum(x['length_m'] for x in r['members'])
        self.assertAlmostEqual(mass,length*r['assumed_section']['mass_per_length_kg_m'],places=12)
        self.assertEqual(len({tuple(sorted((tuple(x['start_m']),tuple(x['end_m'])))) for x in r['members']}),len(r['members']))
        total=sum((np.asarray(x) for x in r['nodal_loads'].values()),start=np.zeros(6))
        np.testing.assert_allclose(total[:3],[0.,-(122+mass)*9.81,0.],atol=1e-8,rtol=0)

    def test_clearance_and_explicit_unqualified_boundaries(self):
        r=self.r;self.assertEqual(r['unintended_clearance_hits'],[]);self.assertFalse(r['complete_inventory']);self.assertFalse(r['dynamic_mount_qualified'])
        self.assertFalse(r['existing_frame_and_connections_qualified']);self.assertEqual(len(r['clamped_dofs']),12)
        self.assertTrue(all(x['intended_connection'] for x in r['clearance_hits']))

    def test_linear_load_scaling_and_force_residual(self):
        a,b=self.r['beam_results']
        np.testing.assert_allclose(b['displacements'],3*np.array(a['displacements']),atol=1e-12,rtol=1e-10)
        self.assertAlmostEqual(b['maximum_von_mises_pa']/a['maximum_von_mises_pa'],3.,places=9)
        self.assertLess(a['maximum_free_dof_residual'],1e-7)

    def test_reused_beam_matches_analytical_cantilever(self):
        section=self.r['assumed_section'];b=frame.beam;L=.7;F=30.
        result=b.beam_solve({'a':(0.,0.,0.),'b':(L,0.,0.)},(b.Member('beam','a','b','ideal rigid'),),{'b':(0.,F,0.,0.,0.,0.)},section,
                            constrained_dofs=tuple(('a',i) for i in range(6)))
        self.assertAlmostEqual(result['displacements'][7],F*L**3/(3*section['young_pa']*section['iz_m4']),places=12)

    def test_wider_members_change_mass_and_response(self):
        other=frame.build(.025);self.assertGreater(other['added_member_mass_kg'],self.r['added_member_mass_kg'])
        self.assertLess(other['beam_results'][0]['maximum_displacement_m'],self.r['beam_results'][0]['maximum_displacement_m'])
        self.assertEqual(other['unintended_clearance_hits'],[])
