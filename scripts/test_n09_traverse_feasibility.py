import math,unittest
from dataclasses import replace
from scripts import n09_traverse_feasibility as f


class Tests(unittest.TestCase):
    def test_catalogue_dimensions_and_independent_euler(self):
        s=f.Screw(fixity='supported-supported');r=f.assess(s,17.,1700.)
        self.assertAlmostEqual(r['required_screw_rpm'],60*17*s.drum_to_screw_ratio/(2*math.pi*s.material_radius_m),places=10)
        I=math.pi*s.root_diameter_m**4/64;Euler=.8*math.pi**2*200e9*I/s.support_span_m**2
        self.assertLess(abs(r['screened_compression_N']/Euler-1),.0003)
        self.assertTrue(r['screw_speed_passed']);self.assertTrue(r['compression_passed']);self.assertIsNone(r['nut_speed_passed'])

    def test_support_and_length_counterexamples(self):
        s=f.Screw();r=f.assess(s,17.,5000.)
        self.assertTrue(r['screw_speed_passed']);self.assertTrue(r['compression_passed'])
        weak=f.assess(replace(s,fixity='fixed-free'),17.,5000.)
        self.assertFalse(weak['screw_speed_passed']);self.assertFalse(weak['compression_passed'])
        long=f.assess(replace(s,support_span_m=1.04),17.,5000.)
        self.assertAlmostEqual(long['screened_screw_rpm'],r['screened_screw_rpm']/4)

    def test_nut_limit_is_not_inferred_from_shaft(self):
        r=f.assess(f.Screw(nut_maximum_rpm=3000.),17.,1700.)
        self.assertTrue(r['screw_speed_passed']);self.assertFalse(r['nut_speed_passed']);self.assertFalse(r['hardware_qualified'])
        for kw in ({'root_diameter_m':.016},{'derating':1.},{'fixity':'two random bearings'},{'support_span_m':0.}):
            with self.assertRaises(ValueError):f.Screw(**kw)


if __name__=='__main__':unittest.main()
