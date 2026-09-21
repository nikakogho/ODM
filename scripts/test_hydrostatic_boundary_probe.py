import unittest
import numpy as np
from scripts import hydrostatic_boundary_probe as probe


class Tests(unittest.TestCase):
    def test_independent_boundary_oracles_and_mesh_scaling(self):
        for flux in ('scalar','directional'):
            previous=None
            for n in (4,8,16,32,64):
                row=probe.probe(n,flux=flux)
                with self.subTest(flux=flux,n=n):
                    self.assertLess(row['maximum_acceleration_oracle_error_m_s2'],2e-5)
                    self.assertLess(row['maximum_gradient_oracle_error_per_s'],1e-8)
                    np.testing.assert_allclose(row['endpoint_traction_error_N'],row['analytic_endpoint_traction_error_N'],atol=1e-8,rtol=0.)
                    self.assertAlmostEqual(row['integrated_absolute_acceleration_m2_s2'],row['analytic_integrated_boundary_residual_m2_s2'],delta=2e-5)
                    if previous is not None:self.assertAlmostEqual(previous/row['integrated_absolute_acceleration_m2_s2'],2.,delta=.001)
                    previous=row['integrated_absolute_acceleration_m2_s2']
    def test_zero_gravity_constant_stress_has_no_cell_residual(self):
        for flux in ('scalar','directional'):
            row=probe.probe(16,gravity=0.,flux=flux)
            self.assertEqual(row['maximum_cable_acceleration_m_s2'],0.)
            self.assertEqual(row['maximum_gradient_oracle_error_per_s'],0.)
    def test_invalid_controls_refused(self):
        for n,g,flux in ((True,9.81,'scalar'),(1,9.81,'scalar'),(129,9.81,'scalar'),(4,float('nan'),'scalar'),(4,-1.,'scalar'),(4,9.81,'invented')):
            with self.assertRaises(ValueError):probe.probe(n,g,flux)


if __name__=='__main__':unittest.main()
