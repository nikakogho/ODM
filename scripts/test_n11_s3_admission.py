import unittest
import numpy as np
from work import n11_s3_admission as admission,n11_existing_frame_interface as frame


class Tests(unittest.TestCase):
    def test_every_gate_required(self):
        for key in ('frame','motion','geometry','join'):
            r=admission.assess(dict(stiff_interface_supported_by_listed_frame=key!='frame'),dict(passed=key!='motion'),dict(passed=key!='geometry'),runtime_join=key!='join')
            self.assertFalse(r['admitted']);self.assertEqual(len(r['failed_checks']),1);self.assertFalse(r['launch_started'])

    def test_synthetic_complete_gate_does_not_claim_mission_was_run(self):
        r=admission.assess(dict(stiff_interface_supported_by_listed_frame=True),dict(passed=True),dict(passed=True),runtime_join=True)
        self.assertTrue(r['admitted']);self.assertFalse(r['launch_started']);self.assertFalse(r['old_supported_mission_reused_as_free'])

    def test_conditional_connected_frame_is_not_a_qualified_mount(self):
        r=admission.assess(dict(nominal_conditional_pass=True,actual_root_load_path_qualified=False),dict(passed=True),dict(passed=True),runtime_join=True)
        self.assertFalse(r['admitted']);self.assertEqual(r['failed_checks'],['actual_root_load_path'])
        r=admission.assess({},dict(passed=True),dict(passed=True),runtime_join=True)
        self.assertFalse(r['admitted'])

    def test_rectangular_bending_and_modulus_scaling(self):
        p=dict(dimensions_m=[.02,.03,.5],rotation=np.eye(3),mass_kg=.81);r=frame.bar_stiffness(p,E=70e9)
        self.assertAlmostEqual(r['rotation_stiffness_Nm_rad'][0,0],4*70e9*.02*.03**3/12/.5,places=8)
        np.testing.assert_allclose(frame.bar_stiffness(p,E=140e9)['rotation_stiffness_Nm_rad'],2*r['rotation_stiffness_Nm_rad'])
        self.assertAlmostEqual(r['implied_density_kg_m3'],2700.)

    def test_stiffness_tensor_rotates_with_member(self):
        R=np.array([[0,0,1],[0,1,0],[-1,0,0]]);p=dict(dimensions_m=[.02,.03,.5],rotation=np.eye(3),mass_kg=.81)
        old=frame.bar_stiffness(p)['rotation_stiffness_Nm_rad'];p['rotation']=R
        np.testing.assert_allclose(frame.bar_stiffness(p)['rotation_stiffness_Nm_rad'],R@old@R.T)


if __name__=='__main__':unittest.main()
