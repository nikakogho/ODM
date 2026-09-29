import unittest
import numpy as np
from scripts import n09_air_kernel as fast,variational_dissipation as old
from experiments import variational_winding as w


class Tests(unittest.TestCase):
    def test_seeded_spatial_material_drag_matches_original(self):
        rng=np.random.default_rng(914);p=old.Parameters()
        for n in (2,8,32):
            m=w.Model(cells=n,outlet=(.1,.2,.3));q,v=w.initial(m,length=8.,stretch=1.001);q[3:6]=(.1,-.2,.3)
            v[:]=rng.normal(0,2.,m.size)
            for order in (2,4,8):
                expected,h,_=old.evaluate_reference(m,q,v,p,order);f,heat=fast.evaluate(m,q,v,p,order)
                np.testing.assert_allclose(f,expected,rtol=1e-11,atol=1e-10);self.assertAlmostEqual(heat,h,delta=1e-9)
                self.assertAlmostEqual(f@v+heat,0.,delta=1e-9)

    def test_still_air_zero_motion_is_exactly_zero(self):
        m=w.Model();q,v=w.initial(m);f,h=fast.evaluate(m,q,v,old.Parameters())
        np.testing.assert_array_equal(f,0.);self.assertEqual(h,0.)


if __name__=='__main__':unittest.main()
