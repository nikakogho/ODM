import unittest
import numpy as np
from scripts.n11_segment_clearance import closest


class Tests(unittest.TestCase):
    def test_crossing_skew_parallel_and_points(self):
        self.assertAlmostEqual(closest([-1,0,0],[1,0,0],[0,-1,0],[0,1,0])['distance_m'],0.)
        self.assertAlmostEqual(closest([-1,0,0],[1,0,0],[0,-1,2],[0,1,2])['distance_m'],2.)
        self.assertAlmostEqual(closest([0,0,0],[1,0,0],[.3,2,0],[.8,2,0])['distance_m'],2.)
        self.assertAlmostEqual(closest([0,0,0],[0,0,0],[2,0,0],[2,0,0])['distance_m'],2.)
        self.assertAlmostEqual(closest([0,0,0],[1,0,0],[2,1,0],[3,1,0])['distance_m'],np.sqrt(2))

    def test_symmetry_reversal_rigid_transform(self):
        rng=np.random.default_rng(1109)
        for _ in range(50):
            points=rng.normal(size=(4,3));a,b,c,d=points;r=closest(a,b,c,d)
            Q,_=np.linalg.qr(rng.normal(size=(3,3)));shift=rng.normal(size=3)
            for found in (closest(c,d,a,b),closest(b,a,c,d),closest(*(points@Q+shift))):
                self.assertAlmostEqual(r['distance_m'],found['distance_m'],places=12)
            p=np.array(r['first_point']);q=np.array(r['second_point'])
            self.assertAlmostEqual(np.linalg.norm(p-q),r['distance_m'],places=12)

    def test_against_independent_bounded_optimization(self):
        from scipy.optimize import minimize
        rng=np.random.default_rng(119)
        for _ in range(30):
            a,b,c,d=rng.normal(size=(4,3));u=b-a;v=d-c;w=a-c
            def f(x):z=w+x[0]*u-x[1]*v;return z@z
            ref=minimize(f,[.5,.5],bounds=[(0,1),(0,1)],tol=1e-12)
            self.assertAlmostEqual(closest(a,b,c,d)['distance_m']**2,ref.fun,places=8)

    def test_invalid_input(self):
        for bad in ([0,1],[0,1,float('nan')]):
            with self.assertRaises(ValueError):closest(bad,[0,0,0],[0,0,0],[1,0,0])


if __name__=='__main__':unittest.main()
