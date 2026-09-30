import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from scripts import n10_mounted_slider as one,n10_mounted_sliders as many


class Tests(unittest.TestCase):
    def member(self,offset=(.2,.1,-.3),axis=(0.,1.,0.)):
        return one.Parameters(54.5,((3.,0.,0.),(0.,4.,0.),(0.,0.,5.)),.25,offset,axis)
    def test_one_member_matches_independent_existing_kernel(self):
        p=self.member();A=many.Assembly((p,));R=Rotation.from_rotvec([.2,-.1,.4]).as_matrix();v=np.arange(7)*.03;x=.001;g=(0.,-9.81,0.)
        actual,reaction=many.acceleration(A,R,[x],v,[37.],gravity=g);expected=one.acceleration(p,R,x,v,37.,gravity=g)
        np.testing.assert_allclose(actual,expected,atol=1e-12);self.assertLess(max(abs(reaction)),1e-11)
        energy,P,L,_=many.totals(A,[.1,.2,.3],R,[x],v,g)
        self.assertAlmostEqual(energy,one.energy(p,[.1,.2,.3],R,x,v,g),delta=1e-12)
        aa,bb=one.momentum(p,[.1,.2,.3],R,x,v);np.testing.assert_allclose(P,aa,atol=1e-12);np.testing.assert_allclose(L,bb,atol=1e-12)
    def test_opposed_equal_internal_actuation_has_no_housing_translation(self):
        A=many.Assembly((self.member((0.,0.,0.),(1.,0.,0.)),self.member((0.,0.,0.),(-1.,0.,0.))))
        a,r=many.acceleration(A,np.eye(3),[0.,0.],np.zeros(8),[100.,100.])
        np.testing.assert_allclose(a,np.r_[np.zeros(6),400.,400.],atol=1e-12)
    def test_one_jammed_piston_does_not_freeze_the_other_or_erase_motion(self):
        A=many.Assembly((self.member(),self.member((-.2,.1,-.3))));v=np.zeros(8)
        a,reactions=many.acceleration(A,np.eye(3),[0.,0.],v,[100.,200.],locked=(0,))
        self.assertEqual(a[6],0.);self.assertNotEqual(a[7],0.);self.assertGreater(abs(reactions[0]),1.);self.assertLess(abs(reactions[1]),1e-10)
        v[6]=1e-10
        with self.assertRaises(ValueError):many.acceleration(A,np.eye(3),[0.,0.],v,[100.,200.],locked=(0,))
    def test_two_member_energy_power_with_asymmetric_offsets(self):
        A=many.Assembly((self.member(),self.member((-.1,.2,.4),(1.,0.,0.))));R=Rotation.from_rotvec([.2,-.1,.4]).as_matrix();v=np.arange(8)*.03;X=np.array([.1,.2,.3]);x=np.array([.001,-.0001]);forces=np.array([32.,-15.]);g=np.array([0.,-9.81,0.]);a,_=many.acceleration(A,R,x,v,forces,gravity=g);h=1e-6;energies=[]
        for sign in (-1,1):
            rr=R@Rotation.from_rotvec(sign*h*v[3:6]).as_matrix();energies.append(many.totals(A,X+sign*h*v[:3],rr,x+sign*h*v[6:],v+sign*h*a,g)[0])
        self.assertAlmostEqual((energies[1]-energies[0])/(2*h),forces@v[6:],delta=1e-6)


if __name__=='__main__':unittest.main()
