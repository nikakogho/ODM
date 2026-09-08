import math
import unittest
import numpy as np
from simulation.src.odm_sim import r13_capstan_helix as m


class CapstanHelixTests(unittest.TestCase):
    def test_six_turn_geometry_length_clearance_and_curvature(self):
        g=m.Geometry(); a=m.frame(g,0.); z=m.frame(g,1.)
        self.assertAlmostEqual(z['point'][2]-a['point'][2],.033)
        self.assertGreater(g.length,6*2*math.pi*.03)
        for u in (.1,.3,.7):
            f=m.frame(g,u); ds=1e-6
            tangent=(m.frame(g,u+ds/g.length)['point']-m.frame(g,u-ds/g.length)['point'])/(2*ds)
            derivative=(m.frame(g,u+ds/g.length)['tangent']-m.frame(g,u-ds/g.length)['tangent'])/(2*ds)
            np.testing.assert_allclose(tangent,f['tangent'],atol=1e-8)
            np.testing.assert_allclose(derivative,-g.curvature*f['radial'],atol=1e-7)
        with self.assertRaises(m.EnergyError): m.Geometry(pitch=.005)

    def test_scalar_stick_condition_does_not_remove_sideways_slip(self):
        g=m.Geometry(); omega=10.; speed=g.radius**2/g.arc_per_radian*omega
        row=m.slip(g,.23,speed,omega)
        self.assertLess(abs(row['along_rope']),1e-15)
        self.assertAlmostEqual(row['sideways'],-g.radius*g.rise_per_radian/g.arc_per_radian*omega)
        self.assertGreater(row['speed'],.008)

    def test_vector_friction_passive_for_random_reversals(self):
        rng=np.random.default_rng(131801); g=m.Geometry()
        for _ in range(1000):
            speed,omega=rng.normal(size=2); u=float(rng.uniform()); normal=float(rng.uniform(0.,100.)); mu=float(rng.uniform(0.,.5))
            row=m.kinetic_port(g,u,float(speed),float(omega),normal,mu)
            self.assertLess(abs(row['power_residual']),1e-12)
            self.assertGreaterEqual(row['heat_power'],0.)
            self.assertLess(abs(row['force_on_rope']@row['radial']),1e-13)

    def test_static_is_not_silently_zero_friction(self):
        with self.assertRaises(m.EnergyError): m.kinetic_port(m.Geometry(),0.,0.,0.,10.,.2)
        self.assertEqual(m.kinetic_port(m.Geometry(),0.,0.,0.,0.,.2)['heat_power'],0.)


if __name__=='__main__': unittest.main()
