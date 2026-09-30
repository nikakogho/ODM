import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import n10_mounted_slider as s


class Tests(unittest.TestCase):
    def setUp(self):self.p=s.Parameters(54.71448,((3.,.1,0.),(.1,4.,0.),(0.,0.,5.)),.5,(.2,-.1,.3),(0.,1.,0.))
    def test_translation_limit_and_no_phantom_external_force(self):
        p=s.Parameters(10.,((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),.5,(0.,0.,0.),(1.,0.,0.))
        a=s.acceleration(p,np.eye(3),0.,np.zeros(7),100.,gravity=(0.,-9.81,0.))
        np.testing.assert_allclose(a,[-10.,-9.81,0.,0.,0.,0.,210.],atol=1e-12)
    def test_random_mass_energy_power_and_momentum(self):
        rng=np.random.default_rng(20260930)
        for _ in range(30):
            R=Rotation.random(random_state=rng).as_matrix();x=rng.uniform(-.001,.003);X=rng.normal(size=3);v=rng.normal(size=7);g=rng.normal(size=3);F=rng.normal(size=3);T=rng.normal(size=3);f=float(rng.normal()*100)
            a=s.acceleration(self.p,R,x,v,f,gravity=g,force_world=F,torque_world=T)
            self.assertGreater(min(np.linalg.eigvalsh(s.geometry(self.p,R,x)[3])),0.)
            h=1e-6;rows=[];mom=[]
            for sign in (-1,1):
                rr=R@Rotation.from_rotvec(sign*h*v[3:6]).as_matrix();xx=X+sign*h*v[:3];stroke=x+sign*h*v[6];vv=v+sign*h*a
                rows.append(s.energy(self.p,xx,rr,stroke,vv,g));mom.append(s.momentum(self.p,xx,rr,stroke,vv))
            power=F@v[:3]+T@(R@v[3:6])+f*v[6]
            self.assertAlmostEqual((rows[1]-rows[0])/(2*h),power,delta=2e-6)
            linear=(mom[1][0]-mom[0][0])/(2*h);angular=(mom[1][1]-mom[0][1])/(2*h)
            np.testing.assert_allclose(linear,(self.p.housing_mass+self.p.moving_mass)*g+F,atol=2e-6,rtol=0)
            r=s.geometry(self.p,R,x)[0]
            expected=np.cross(X,self.p.housing_mass*g+F)+np.cross(X+R@r,self.p.moving_mass*g)+T
            np.testing.assert_allclose(angular,expected,atol=2e-6,rtol=0)
    def test_world_frame_rotation_covariance(self):
        R=Rotation.from_rotvec([.1,.2,.3]).as_matrix();Q=Rotation.from_rotvec([.7,-.1,.5]).as_matrix();v=np.arange(7)*.03;g=np.array([0.,-9.81,0.]);F=np.array([1.,2.,3.]);T=np.array([.4,.5,.6])
        a=s.acceleration(self.p,R,.001,v,4.,gravity=g,force_world=F,torque_world=T)
        transformed=v.copy();transformed[:3]=Q@v[:3]
        b=s.acceleration(self.p,Q@R,.001,transformed,4.,gravity=Q@g,force_world=Q@F,torque_world=Q@T)
        np.testing.assert_allclose(b,np.r_[Q@a[:3],a[3:]],atol=1e-12)
    def test_invalid_rotation_mass_inertia(self):
        with self.assertRaises(ValueError):s.geometry(self.p,np.diag([1.,1.,-1.]),0.)
        with self.assertRaises(ValueError):s.Parameters(-1.,self.p.housing_inertia,.5,(0.,0.,0.),(1.,0.,0.))
        with self.assertRaises(ValueError):s.Parameters(1.,((10.,0.,0.),(0.,1.,0.),(0.,0.,1.)),.5,(0.,0.,0.),(1.,0.,0.))


if __name__=='__main__':unittest.main()
