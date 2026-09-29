import unittest
import numpy as np
from scripts import n09_guide_profile as profile,n09_rolling_guide as rolling


class Tests(unittest.TestCase):
    def test_distance_and_gradient_against_independent_sampled_contour(self):
        R=.03;M=.032;r=.006;W=.007;opening=np.sqrt(r*r-(M-R)**2);theta0=np.arccos((R-M)/r)
        th=np.linspace(theta0,2*np.pi-theta0,10001)
        contour=np.vstack((np.column_stack((M+r*np.cos(th),r*np.sin(th))),
            np.column_stack((np.full(10001,R),np.linspace(opening,W,10001))),
            np.column_stack((np.full(10001,R),np.linspace(-W,-opening,10001))),
            np.column_stack((np.linspace(0.,R,10001),np.full(10001,W))),
            np.column_stack((np.linspace(0.,R,10001),np.full(10001,-W)))))
        for point in np.random.default_rng(85).uniform([.001,-.015],[.05,.015],(200,2)):
            depth,n,_=profile.closest(*point,R,M,r,W)
            self.assertLess(abs(abs(depth)-np.min(np.linalg.norm(contour-point,axis=1))),2e-7)
            h=1e-8
            grad=np.array([(profile.closest(*(point+np.eye(2)[i]*h),R,M,r,W)[0]-profile.closest(*(point-np.eye(2)[i]*h),R,M,r,W)[0])/(2*h) for i in range(2)])
            np.testing.assert_allclose(grad,-n,atol=1e-6)

    def test_axial_cap_and_deep_axis(self):
        g=rolling.Guide((0.,0.,0.));axis=np.array([0.,0.,1.])
        depth,n,_=rolling.surface(np.array([0.,0.,g.half_width+.001]),axis,g,.0025)
        self.assertAlmostEqual(depth,.0015);np.testing.assert_array_equal(n,axis)
        with self.assertRaises(ValueError):rolling.surface(np.zeros(3),axis,g,.0025)
        with self.assertRaises(ValueError):rolling.Guide((0.,0.,0.),half_width=.001)

    def test_corner_force_potential_gradient_in_three_dimensions(self):
        g=rolling.Guide((0.,0.,0.));axis=np.array([0.,0.,1.]);p=np.array([g.outer_radius+.0008,0.,g.half_width+.0008])
        depth,n,_=rolling.surface(p,axis,g,.0025);h=1e-8
        def U(x):d=rolling.surface(x,axis,g,.0025)[0];return .5*g.stiffness*max(d,0.)**2
        grad=np.array([(U(p+np.eye(3)[i]*h)-U(p-np.eye(3)[i]*h))/(2*h) for i in range(3)])
        np.testing.assert_allclose(-grad,g.stiffness*depth*n,rtol=1e-8,atol=1e-4)


if __name__=='__main__':unittest.main()
