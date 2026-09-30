import unittest
import numpy as np
from scripts import n09_branch_guide_tangent as branch,n09_rolling_guide as rolling,n09_rolling_tangent as old,n09_rolling_guide_kernel as port


class Tests(unittest.TestCase):
    def fixture(self):
        g=port.parameters(rolling.Guide((0.,0.,0.),outer_radius=.03,groove_major_radius=.032,groove_minor_radius=.006,half_width=.007))
        return g,np.array([0.,0.,1.]),np.array([0.,.02,.01]),.0025

    def test_inactive_near_contact_has_zero_derivative(self):
        g,axis,v,r=self.fixture();x=np.array([.0285+1e-9,0.,0.]);E,F,C,f=branch.point_blocks(x,v,axis,g,r,0.,1e-7)
        for a in (E,F,C,f):np.testing.assert_array_equal(a,0.)
        # Old central stencil crosses into contact and creates fake stiffness.
        d=np.array([1e-7,0.,0.]);p=old.local(x+d,v,axis,g,r)[0];m=old.local(x-d,v,axis,g,r)[0]
        self.assertGreater(np.linalg.norm((p-m)/2e-7),1e7)

    def test_active_branch_matches_small_non_crossing_physical_stencil(self):
        g,axis,v,r=self.fixture();x=np.array([.0285-1e-9,0.,0.]);E,F,C,f=branch.point_blocks(x,v,axis,g,r,0.,1e-7)
        K=np.zeros((3,3));h=1e-10
        for j in range(3):
            d=np.eye(3)[j]*h;ep,fp,_=old.local(x+d,v,axis,g,r);em,fm,_=old.local(x-d,v,axis,g,r);K[:,j]=(ep+fp-em-fm)/(2*h)
        np.testing.assert_allclose(E+F,K,rtol=2e-7,atol=.2)
        _,referenceF,referenceC=old.local(x,v,axis,g,r)
        np.testing.assert_allclose(f,referenceF,rtol=1e-12,atol=1e-12);np.testing.assert_allclose(C,referenceC,rtol=1e-12,atol=1e-12)
        self.assertLessEqual(max(np.linalg.eigvalsh(C)),1e-10)

    def test_complete_assembled_derivative_and_interval(self):
        from dataclasses import replace
        from scripts import n09_direct_initial as initial,n09_brake_branch_tangent as tangent,physical_increment_jacobian as numerical,n05_stiff_interval as stiff
        _,m,e,s,fixed,_=initial.fixture(8)
        s=replace(s,drive=replace(s.drive,mode='brake',isolated=True),modes=(2,0))
        prepared=tangent.Prepared(m,e,s.drive,fixed)
        origin,rhs,_=initial.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
        J=prepared.evaluate(m,e,s.drive,fixed,False)
        ref=numerical.evaluate(lambda t,z:rhs(origin+z),0.,np.zeros_like(origin),origin,1e-7)
        np.testing.assert_allclose(J[:-1],ref[:-1],atol=1.,rtol=2e-5)
        self.assertLess(np.linalg.norm(J[:-1]-ref[:-1])/np.linalg.norm(ref[:-1]),1e-6)
        kw=dict(fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=1e-6,maximum_step=.0002)
        a,ra=stiff.advance(m,e,s,.001,mechanical_jacobian='brake-only-local',**kw)
        b,rb=stiff.advance(m,e,s,.001,mechanical_jacobian='brake-only-branch',**kw)
        self.assertIsNone(ra['event']);self.assertIsNone(rb['event']);self.assertEqual(rb['mechanical_jacobian'],'brake-only-branch')
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(a.drive,key),getattr(b.drive,key),atol=2e-6,rtol=0.)
        self.assertLess(abs(a.drive.environment_heat-b.drive.environment_heat),1e-7)
        with self.assertRaises(ValueError):tangent.Prepared(m,e,replace(s.drive,isolated=False),fixed)


if __name__=='__main__':unittest.main()
