import unittest
import numpy as np
from scripts import load_path_diagnostics as d


class LoadPathTests(unittest.TestCase):
    def test_offset_load_moment_and_world_angular_speed(self):
        m=d.w.Model(person_mass=120.,person_position=(-.15,-.2,.05),outlet=(0.,.2,.1));q,v=d.w.initial(m);v[5]=1.;row=d.observe(m,q,v,100.);np.testing.assert_allclose(row['traction_moment_about_person_nm'],(0.,5.,-40.),atol=1e-12);self.assertAlmostEqual(row['body_angular_speeds_rad_s'][0],1.)

    def test_aligned_static_load_has_zero_moment(self):
        m=d.w.Model(person_mass=120.,person_position=(-.3,0.,0.),outlet=(0.,0.,0.));q,v=d.w.initial(m);row=d.observe(m,q,v,100.);np.testing.assert_allclose(row['traction_moment_about_person_nm'],0.,atol=1e-12);self.assertEqual(row['body_angular_speeds_rad_s'],[0.,0.])


if __name__=='__main__':unittest.main()
