import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_error_scales as scale
from work.n09_route_development import rolling_probe as probe


class Tests(unittest.TestCase):
    def test_units_layout_and_refinement(self):
        _,m,e,s,fixed,_=probe.fixture(8)
        origin,rhs,_=probe.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True)
        atol=scale.held_guide(m,e,s.drive,fixed,origin,1e-6);fine=scale.held_guide(m,e,s.drive,fixed,origin,1e-7)
        n=rhs.coordinate_count;active=scale.tangent.ports.Sticking(m.mechanical,np.asarray(s.drive.q),np.asarray(s.drive.v),clutch=True,brake=True,fixed=fixed).active
        np.testing.assert_allclose(fine,atol/10,rtol=1e-15)
        np.testing.assert_array_equal(atol[:n],np.full(n,1e-8))
        self.assertEqual(atol[n+list(active).index(m.mechanical.guide_index)],.001)
        np.testing.assert_array_equal(atol[2*n:],np.full(13,1e-8))
        with self.assertRaises(ValueError):scale.held_guide(m,e,replace(s.drive,mode='free'),fixed,origin,1e-6)
        with self.assertRaises(ValueError):scale.held_guide(m,e,s.drive,fixed,origin[:-1],1e-6)


if __name__=='__main__':unittest.main()
