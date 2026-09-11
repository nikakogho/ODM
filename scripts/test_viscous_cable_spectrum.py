import unittest
import numpy as np
from scripts import viscous_cable_spectrum as s,variational_dissipation as d


class ViscousSpectrumTests(unittest.TestCase):
    def test_matrix_matches_force_passivity_and_zero_limit(self):
        m=s.w.Model(cells=4,ea=6000.);q,v=s.w.initial(m,length=.3,stretch=1.001);v=np.linspace(-1e-5,1e-5,m.size);matrix=s.damping(m,q,6.)
        force,air,heat=d.evaluate(m,q,v,d.Parameters(air_density=0.,strain_viscosity=6.))
        np.testing.assert_allclose(force,-matrix@v,atol=1e-14);self.assertAlmostEqual(heat,float(v@matrix@v),places=14);self.assertEqual(air,0.)
        self.assertGreaterEqual(np.linalg.eigvalsh(matrix)[0],-1e-10);np.testing.assert_array_equal(s.damping(m,q,0.),0.)

    def test_finer_viscous_mesh_is_more_stiff(self):
        rows=[s.spectrum(s.w.Model(cells=n,ea=6000.),.3,6.) for n in (4,8,16)]
        self.assertGreater(rows[2]['maximum_decay_rate_s'],3*rows[1]['maximum_decay_rate_s']);self.assertLess(rows[2]['rk4_stability_bound_s'],rows[1]['rk4_stability_bound_s']/3)
        q,v=s.w.initial(s.w.Model(),stretch=1.)
        with self.assertRaises(ValueError):s.damping(s.w.Model(),q,6.)


if __name__=='__main__':unittest.main()
