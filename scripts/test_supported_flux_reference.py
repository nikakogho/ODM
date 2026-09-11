import unittest
import numpy as np
from scripts.run_supported_flux_reference import fixture,h


class SupportedFluxTests(unittest.TestCase):
    def test_actual_winding_radius_explains_capacity_threshold(self):
        m,s=fixture(8);r=h.drive.rigid.reel.geometry(m.mechanical,s.physical[6])['radius']
        self.assertAlmostEqual(r,.06959705453537528,places=14)
        high=h.drive.evaluate(m,s.physical,caps=(0.,150.))[1];low=h.drive.evaluate(m,s.physical,caps=(0.,100.))[1]
        self.assertEqual(high['modes'],(2,0));self.assertEqual(low['modes'],(2,1))
        self.assertTrue(109.<abs(high['port_forces'][1])<110.)

    def test_receiver_supplies_all_weight_and_capacity_is_not_certification(self):
        for n in (4,8,16):
            m,s=fixture(n);env=h.drive.rigid.environment(m,s.physical);total=m.mechanical.dry_mass+m.mechanical.hook_mass+m.mechanical.total_length*m.mechanical.material.density
            np.testing.assert_allclose(env['forces'][1],[0.,9.81*total,0.],atol=1e-10)
            dy,row=h.drive.evaluate(m,s.physical,caps=(0.,150.));self.assertLess(abs(dy[7]),1e-10);self.assertEqual(dy[-1],0.)
            self.assertLess(abs(row['power_residual']),1e-10)


if __name__=='__main__':unittest.main()
