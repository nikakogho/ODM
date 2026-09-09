import unittest
import numpy as np
from simulation.scripts.r1303_resolution_scales import band_matrix,scales


class ResolutionScaleTests(unittest.TestCase):
    def test_band_mapping_matches_every_in_band_entry(self):
        rng=np.random.default_rng(4303); dense=rng.normal(size=(17,17)); band=np.zeros((11,17))
        for i in range(17):
            for j in range(17):
                if abs(i-j)<=5: band[5+i-j,j]=dense[i,j]
                else: dense[i,j]=0
        np.testing.assert_array_equal(band_matrix(band).toarray(),dense)
        with self.assertRaises(ValueError): band_matrix(np.zeros((9,10)))

    def test_geometry_and_units_and_refinement_scaling(self):
        a=scales(128,.0325,40.,1e9,.015,2.5e6); b=scales(256,.0325,40.,1e9,.015,2.5e6)
        self.assertAlmostEqual(a['continuum_penetration_scale_m'],40/(.0325*1e9))
        self.assertAlmostEqual(a['chord_sagitta_m'],.0325*(1-np.cos(np.pi/128)),places=17)
        self.assertAlmostEqual(a['chord_sagitta_m']/b['chord_sagitta_m'],4,places=3)
        self.assertAlmostEqual(a['normal_oscillator_frequency_rad_s']**2,1e9/.015,places=4)
        for mesh in (True,2,128.0):
            with self.assertRaises(ValueError): scales(mesh,.0325,40.,1e9,.015,2.5e6)
