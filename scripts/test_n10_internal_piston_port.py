import unittest
import numpy as np
from scripts import n10_internal_piston_port as p,n10_mounted_sliders as oracle


class Tests(unittest.TestCase):
    def fixture(self):return p.Pistons((.25,.25),((.2,0.,0.),(-.2,0.,0.)),((0.,1.,0.),(0.,1.,0.)))
    def test_random_generalized_accelerations_match_independent_body_rate_kernel(self):
        rng=np.random.default_rng(173);P=self.fixture();dry=55.;I=np.diag([3.,4.,5.]);rest,com,IR=p.residual_inventory(P,dry,I);np.testing.assert_allclose(com,0.)
        members=tuple(oracle.single.Parameters(rest,tuple(map(tuple,IR)),mass,offset,axis) for mass,offset,axis in zip(P.masses,P.offsets,P.axes));assembly=oracle.Assembly(members)
        for _ in range(12):
            q=np.r_[rng.normal(size=3),rng.normal(size=3)*.3];v=rng.normal(size=6);x=rng.uniform(-.0001,.002,2);pv=rng.normal(size=2)*.02;force=rng.normal(size=2)*100;g=np.array([0.,-9.81,0.]);R,J=p.w.rotation(q[3:6]);omega=R.T@J@v[3:6]
            eps=1e-25;Jdot=p.w.rotation(q[3:6].astype(complex)+1j*eps*v[3:6])[1].imag/eps
            M=np.zeros((6,6));M[:3,:3]=dry*np.eye(3);M[3:6,3:6]=J.T@R@I@R.T@J
            base_acc=np.r_[g,np.linalg.solve(J,R@np.linalg.solve(I,-np.cross(omega,I@omega))-Jdot@v[3:6])]
            extended,F,_=p.augment(P,M,M@base_acc,q,v,x,pv,force,g);actual=np.linalg.solve(extended,F)
            expected,_=oracle.acceleration(assembly,R,x,np.r_[v[:3],omega,pv],force,gravity=g)
            np.testing.assert_allclose(actual[:3],expected[:3],atol=1e-10)
            np.testing.assert_allclose(R.T@(J@actual[3:6]+Jdot@v[3:6]),expected[3:6],atol=1e-10)
            np.testing.assert_allclose(actual[6:],expected[6:],atol=1e-10)
    def test_frozen_point_does_not_duplicate_inventory(self):
        P=self.fixture();phi=np.array([.2,.3,-.1]);v=np.r_[np.arange(6)*.1,[0.,0.]];dM=p.delta_mass(P,phi,np.zeros(2))
        np.testing.assert_allclose(dM[:6,:6],0.,atol=1e-14);self.assertAlmostEqual(float(v@dM@v),0.)
        self.assertAlmostEqual(float(p.delta_potential(P,phi,np.zeros(2),[0.,-9.81,0.])),0.)
    def test_held_body_recovers_axial_gravity_and_internal_force(self):
        P=self.fixture();phi=np.array([.2,.3,-.1]);dm,dF,_,_=p.correction(P,phi,np.zeros(6),[.001,.002],[0.,0.],[0.,-9.81,0.]);R,_=p.w.rotation(phi)
        np.testing.assert_allclose(np.linalg.solve(dm[6:,6:],dF[6:]),[np.array([0.,-9.81,0.])@R@np.array(axis) for axis in P.axes],atol=1e-12)
    def test_impossible_mass_or_tensor_subtraction_rejected(self):
        with self.assertRaises(ValueError):p.residual_inventory(self.fixture(),.1,np.eye(3))
        with self.assertRaises(ValueError):p.residual_inventory(self.fixture(),55.,np.eye(3)*.001)


if __name__=='__main__':unittest.main()
