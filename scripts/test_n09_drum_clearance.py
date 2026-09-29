import unittest
from scripts import n09_drum_clearance as d,n09_direct_package as package


class Tests(unittest.TestCase):
    def test_radial_minimum_and_axial_clipping(self):
        self.assertEqual(d.radial_interval([1.,0.,-1.],[1.,0.,1.],-.1,.1,0.),(1.,2**.5))
        self.assertIsNone(d.radial_interval([1.,1.,-1.],[1.,1.,1.],-.1,.1,.01))
        a=d.radial_interval([0.,0.,0.],[2.,2.,0.],1.,1.5,0.)
        self.assertEqual(a,(1.,1.5))

    def test_tangent_barrel_and_flange_intersection(self):
        g=package.reference(8)['package']['drum'];R=g['core_radius_m']+g['barrel_wall_m']+.0025
        self.assertTrue(d.inspect([[R,0.,0.],[R,0.,.12]],g,.0025)['passed'])
        self.assertFalse(d.inspect([[R-.001,0.,0.],[R-.001,0.,.12]],g,.0025)['passed'])
        r=d.inspect([[.06,.19,0.],[.06,.22,0.]],g,.0025)
        self.assertFalse(r['passed']);self.assertEqual(r['solids'][2]['segments'],[0])


if __name__=='__main__':unittest.main()
