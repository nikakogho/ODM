from dataclasses import replace
import math,unittest
from work import n10_dog_geometry as d


class Tests(unittest.TestCase):
    def test_annular_pair_and_removed_pocket_mass(self):
        g=d.Geometry();a=d.assess(g)
        annulus=math.pi*(.045**2-.0175**2)*.012*7850
        self.assertAlmostEqual(a['male_mass_kg'],annulus+6*.014*.014*.006*7850)
        self.assertAlmostEqual(a['female_mass_kg'],annulus-6*.0141*.0141*.006*7850)
        self.assertGreater(a['male_J_kg_m2'],a['female_J_kg_m2'])
        self.assertFalse(a['complete_mass']);self.assertFalse(a['hardware_qualified'])

    def test_actual_corner_phase_and_periodicity(self):
        g=d.Geometry();a=d.assess(g);window=a['phase_half_window_rad']
        self.assertTrue(d.phase_fits(g,.999*window));self.assertFalse(d.phase_fits(g,1.001*window))
        for n in range(-5,6):
            self.assertTrue(d.phase_fits(g,n*2*math.pi/g.dogs))
            self.assertFalse(d.phase_fits(g,(n+.5)*2*math.pi/g.dogs))
        # Outer corners, not merely the pitch radius, limit engagement.
        self.assertLess(window,g.pocket_clearance_m/(2*g.dog_radius_m))

    def test_load_and_notch_scaling_and_invalid_geometry(self):
        g=d.Geometry();a=d.assess(g);b=d.assess(g,load_sharing=3);c=d.assess(g,torque_Nm=320)
        self.assertAlmostEqual(b['necessary_yield_ratio'],3*a['necessary_yield_ratio'])
        self.assertAlmostEqual(c['necessary_yield_ratio'],a['necessary_yield_ratio']/2)
        for kw in (dict(dog_length_m=.02),dict(outer_radius_m=.03),dict(dogs=100),dict(density_kg_m3=float('nan'))):
            with self.assertRaises(ValueError):replace(g,**kw)


if __name__=='__main__':unittest.main()
