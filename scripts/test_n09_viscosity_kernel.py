import unittest
import numpy as np
from scripts import n09_viscosity_kernel as fast,variational_dissipation as old
from experiments import variational_winding as w


class Tests(unittest.TestCase):
    def test_seeded_rotating_moving_material_matches_original(self):
        rng=np.random.default_rng(913)
        for n in (2,8,32):
            m=w.Model(cells=n,outlet=(.1,.2,.3));q,v=w.initial(m,length=8.,stretch=1.001)
            q[3:6]=(.1,-.2,.3);v[:]=rng.normal(0,.2,m.size)
            for scale in (.9,1.,1.1):
                z=q.copy();z[7:7+3*n]*=scale
                expected,air,heat=old.evaluate_reference(m,z,v,old.Parameters(air_density=0.,strain_viscosity=20.))
                f,h=fast.evaluate(m,z,v,20.)
                np.testing.assert_allclose(f,expected,atol=2e-9,rtol=2e-11);self.assertAlmostEqual(h,heat,delta=1e-8)
                self.assertAlmostEqual(f@v+h,0.,delta=1e-8)

    def test_no_force_on_true_slack(self):
        m=w.Model();q,v=w.initial(m,length=1.,stretch=.9);v[6]=-1.
        f,h=fast.evaluate(m,q,v,20.);np.testing.assert_array_equal(f,0.);self.assertEqual(h,0.)


if __name__=='__main__':unittest.main()
