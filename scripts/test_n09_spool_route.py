import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import n09_spool_route as route


class Tests(unittest.TestCase):
    def test_seeded_cylinder_tangency_and_direct_torque(self):
        rng=np.random.default_rng(3728)
        for _ in range(100):
            R=Rotation.random(random_state=rng).as_matrix();c=rng.normal(size=3);a=R[:,2]
            r=rng.uniform(.02,.10);x=rng.uniform(-.06,.06);g=c+R@np.array([rng.uniform(.2,.7),0.,rng.uniform(-.1,.1)])
            for branch in (-1,1):
                t=route.tangent(c,a,r,x,g,branch);p=np.array(t.pickup);d=np.array(t.direction);arm=p-c-x*a
                self.assertAlmostEqual(np.linalg.norm(arm),r,places=12)
                self.assertAlmostEqual((p-c)@a,x,places=12)
                self.assertAlmostEqual(arm@d,0.,places=12)
                np.testing.assert_allclose(p+t.span*d,g,atol=1e-12,rtol=0)
                self.assertAlmostEqual(abs(np.cross(p-c,d)@a),r*np.cos(t.fleet_rad),places=12)

    def test_rigid_transform_covariance_and_force_balance(self):
        c=np.array([.1,.2,.3]);a=np.array([0.,1.,0.]);g=np.array([.4,.1,.2]);d=np.array([0.,0.,1.]);r=.05;x=.02
        t=route.tangent(c,a,r,x,g);R=Rotation.from_rotvec([.4,-.2,.1]).as_matrix();b=np.array([1.,-2.,3.])
        u=route.tangent(R@c+b,R@a,r,x,R@g+b)
        np.testing.assert_allclose(u.pickup,R@np.array(t.pickup)+b,atol=1e-12)
        np.testing.assert_allclose(route.reaction(u,1600.,R@d),R@route.reaction(t,1600.,d),atol=1e-10)
        # Spool force plus guide reaction equals the outgoing line force.
        np.testing.assert_allclose(1600*np.array(t.direction)+route.reaction(t,1600,d),1600*d,atol=1e-12)

    def test_virtual_work_of_axial_guide_motion(self):
        c=[0.,0.,0.];a=np.array([0.,1.,0.]);g=np.array([0.,.04,.2]);r=.05;x=-.02;eps=1e-7
        t=route.tangent(c,a,r,x,g)
        derivative=(route.tangent(c,a,r,x,g+eps*a).span-route.tangent(c,a,r,x,g-eps*a).span)/(2*eps)
        self.assertAlmostEqual(derivative,np.array(t.direction)@a,delta=1e-9)

    def test_invalid_and_zero_fleet(self):
        t=route.tangent([0.,0.,0.],[0.,1.,0.],.05,.02,[0.,.02,.2])
        self.assertAlmostEqual(t.fleet_rad,0.);self.assertAlmostEqual(abs(t.torque_per_tension),.05)
        for g in ([0.,0.,.05],[0.,0.,.04],[0.,0.,float('nan')]):
            with self.assertRaises(ValueError):route.tangent([0.,0.,0.],[0.,1.,0.],.05,0.,g)


if __name__=='__main__':unittest.main()
