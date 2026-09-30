import math,unittest
from work.n09_swivel_bearing_screen import reactions


class Bearings(unittest.TestCase):
    def test_independent_ninety_degree_statics(self):
        r=reactions(1700.,.03,math.pi/2,.01,.04)
        self.assertAlmostEqual(r['near_radial_N'],-3400.)
        self.assertAlmostEqual(r['far_radial_N'],1700.)
        self.assertAlmostEqual(r['thrust_N'],1700.)

    def test_force_moment_closure_and_scaling(self):
        for angle in (.3,1.,2.5):
            first=reactions(1700.,.0285,angle,.012,.08);second=reactions(3400.,.0285,angle,.012,.08)
            self.assertLess(abs(first['force_residual_N']),1e-10);self.assertLess(abs(first['moment_residual_Nm']),1e-10)
            self.assertAlmostEqual(second['near_radial_N'],2*first['near_radial_N'])

    def test_invalid_geometry(self):
        with self.assertRaises(ValueError):reactions(1000.,.03,math.pi/2,.01,0.)


if __name__=='__main__':unittest.main()
