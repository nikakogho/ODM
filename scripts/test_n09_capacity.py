import unittest
import numpy as np
from scripts import n09_capacity as capacity


class Tests(unittest.TestCase):
    def test_fresh_fixture_is_unstrained_and_has_no_hidden_support_work(self):
        c,m,e,s,fixed,info=capacity.fixture(16);mm=m.mechanical;q=np.asarray(s.drive.q);v=np.asarray(s.drive.v)
        p=capacity.a.w.kinematics(mm,q)[3]
        np.testing.assert_allclose(np.linalg.norm(np.diff(p,axis=0),axis=1),q[6]/mm.cells,atol=1e-13)
        np.testing.assert_array_equal(v[list(fixed)],0.);self.assertNotIn(6,fixed)
        self.assertEqual(e.base.springs,());self.assertEqual(e.extra(q,v)[2],0.)
        self.assertEqual(mm.gravity,(0.,0.,0.));self.assertFalse(info['launcher_active']);self.assertFalse(info['receiver_active'])

    def test_existing_end_stop_conservative_and_passive_both_directions(self):
        c,m,e,s,_,_=capacity.fixture(8);q=np.asarray(s.drive.q).copy();q[6]=19.77
        zero=np.zeros(m.mechanical.size);elastic=e.extra(q,zero)[0];h=1e-6
        plus=q.copy();minus=q.copy();plus[6]+=h;minus[6]-=h
        self.assertAlmostEqual(elastic[6],-(e.extra(plus,zero)[2]-e.extra(minus,zero)[2])/(2*h),delta=1e-5)
        for speed in (-30.,-2.,0.,2.,30.):
            v=zero.copy();v[6]=speed;f,H,U=e.extra(q,v)
            self.assertGreaterEqual(H,0.);self.assertAlmostEqual((f-elastic)@v+H,0.,delta=1e-9)


if __name__=='__main__':unittest.main()
