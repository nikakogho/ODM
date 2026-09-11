import unittest
import numpy as np
from scripts import flux_storage_geometry as g


class StorageGeometryTests(unittest.TestCase):
    def test_volume_polar_inertia_and_derivatives(self):
        p=g.Winding();rng=np.random.default_rng(2309)
        for paid in rng.uniform(.1,24.9,30):
            paid=float(paid);r=g.inventory(p,.05,25.,paid,.2,.001);stored=25-paid
            self.assertAlmostEqual(np.pi*(r['radius']**2-.05**2)*p.drum_width*p.packing,np.pi*p.line_diameter**2/4*stored,places=14)
            self.assertAlmostEqual(r['rope_inertia'],.5*r['stored_mass']*(r['radius']**2+.05**2),places=14)
            a=g.inventory(p,.05,25.,paid-1e-5,.2,.001);b=g.inventory(p,.05,25.,paid+1e-5,.2,.001)
            np.testing.assert_allclose([(b['radius']-a['radius'])/2e-5,(b['effective_mass']-a['effective_mass'])/2e-5],[r['radius_derivative'],r['effective_mass_derivative']],rtol=1e-7,atol=1e-9)

    def test_constant_radius_limit_and_capacity_rejection(self):
        r=g.inventory(g.Winding(line_diameter=1e-9),.05,25.,1.,.2,.001)
        self.assertAlmostEqual(r['radius'],.05,places=13);self.assertAlmostEqual(r['effective_mass'],.001/.05**2+.2*24,places=11)
        with self.assertRaises(ValueError):g.inventory(g.Winding(flange_radius=.051),.05,25.,1.,.2,.001)
        with self.assertRaises(ValueError):g.inventory(g.Winding(),.05,25.,26.,.2,.001)


if __name__=='__main__':unittest.main()
