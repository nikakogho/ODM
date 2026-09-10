import unittest
import numpy as np
from scripts import spherical_strap_route as s


class RouteTests(unittest.TestCase):
    def geometry(self):return np.array((-.4,.1,0.)),np.array((.35,.12,.04)),np.zeros(3),.2

    def test_shortest_route_exterior_tangencies(self):
        a,b,c,r=self.geometry();row=s.route(a,b,c,r);self.assertGreater(row['length'],np.linalg.norm(b-a));self.assertGreater(row['contact_angle'],0.)
        for endpoint,tangent in ((a,row['tangent_a']),(b,row['tangent_b'])):
            self.assertAlmostEqual(np.linalg.norm(tangent-c),r,places=12);self.assertAlmostEqual(float((endpoint-tangent)@(tangent-c)),0.,places=12)

    def test_length_gradient_all_three_points(self):
        a,b,c,r=self.geometry();row=s.route(a,b,c,r)
        for index,key in enumerate(('gradient_a','gradient_b','gradient_center')):
            gradient=np.zeros(3)
            for k in range(3):
                plus=[a.copy(),b.copy(),c.copy()];minus=[a.copy(),b.copy(),c.copy()];plus[index][k]+=1e-6;minus[index][k]-=1e-6;gradient[k]=(s.route(*plus,r)['length']-s.route(*minus,r)['length'])/2e-6
            np.testing.assert_allclose(row[key],gradient,atol=1e-9,rtol=0.)

    def test_unobstructed_route_and_touch_transition(self):
        for height in (.3,.2,.2+1e-8,.2-1e-8):
            row=s.route((-.4,height,0.),(.4,height,0.),(0.,0.,0.),.2);self.assertAlmostEqual(row['length'],.8,places=10)
        row=s.route((-.4,.3,0.),(.4,.3,0.),(0.,0.,0.),.2);self.assertEqual(row['contact_angle'],0.)

    def test_force_and_moment_invariance(self):
        a,b,c,r=self.geometry();row=s.route(a,b,c,r);ga,gb,gc=[row[k] for k in ('gradient_a','gradient_b','gradient_center')]
        np.testing.assert_allclose(ga+gb+gc,0.,atol=1e-14);np.testing.assert_allclose(np.cross(a,ga)+np.cross(b,gb)+np.cross(c,gc),0.,atol=1e-14)
        rotation,_=np.linalg.qr(np.random.default_rng(4).normal(size=(3,3)));shift=np.array((1.,2.,3.));moved=s.route(rotation@a+shift,rotation@b+shift,rotation@c+shift,r);self.assertAlmostEqual(row['length'],moved['length'],places=12);np.testing.assert_allclose(moved['gradient_a'],rotation@ga,atol=1e-12)

    def test_interior_and_ambiguous_endpoints_rejected(self):
        with self.assertRaises(ValueError):s.route((0.,0.,0.),(1.,0.,0.),(0.,0.,0.),.2)
        with self.assertRaises(ValueError):s.route((-1.,0.,0.),(1.,0.,0.),(0.,0.,0.),.2)


if __name__=='__main__':unittest.main()
