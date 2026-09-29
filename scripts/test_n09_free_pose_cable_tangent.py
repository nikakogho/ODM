from dataclasses import replace
import unittest
import numpy as np
from scripts import n04_model as a,n09_direct_package as package,n09_free_pose_cable_tangent as tangent,n09_free_tangent as reference
from experiments import variational_compiled as compiled


class Tests(unittest.TestCase):
    def fixture(self):
        m,e,s,_=a.build(package.reference(8));mm=m.mechanical;q=np.array(s.drive.q);q[3:6]+=[.07,-.05,.03]
        origin=a.w.kinematics(mm,q)[3][0];direction=np.array([.1,1.,-.2]);direction/=np.linalg.norm(direction)
        for i,x in enumerate(a.w.reference_knots(mm,q[6])[1:]):q[7+3*i:10+3*i]=origin+1.01*x*direction
        v=np.random.default_rng(90212).normal(0,.002,mm.size);v[6]=v[-1]=0.
        return m,e,replace(s.drive,q=tuple(q),v=tuple(v),isolated=True,mode='both')

    def test_force_kernel_and_all_active_rotating_columns(self):
        m,e,s=self.fixture();q=np.array(s.q);v=np.array(s.v);mm=m.mechanical
        active=[i for i in range(mm.size) if i not in (6,mm.size-1)]
        for eta in (0.,20.):
            env=replace(e,base=replace(e.base,dissipation=replace(e.base.dissipation,strain_viscosity=eta)))
            F,K,C=tangent.blocks(m,env,q,v)
            np.testing.assert_allclose(tangent.force_kernel(compiled.parameters(mm),q,v,eta),F,atol=1e-9,rtol=1e-10)
            eps=1e-7
            def force(q,v):return reference.cable_port(m,env.base,q,v,False)[0]
            kk=[];cc=[]
            for i in active:
                delta=np.eye(mm.size)[i]*eps
                kk.append((force(q+delta,v)-force(q-delta,v))/(2*eps))
                cc.append((force(q,v+delta)-force(q,v-delta))/(2*eps))
            kk=np.column_stack(kk)[active];cc=np.column_stack(cc)[active]
            np.testing.assert_allclose(K[np.ix_(active,active)],kk,atol=.03,rtol=2e-5)
            np.testing.assert_allclose(C[np.ix_(active,active)],cc,atol=.03,rtol=2e-5)
            self.assertLess(np.linalg.norm(K[np.ix_(active,active)]-kk)/np.linalg.norm(kk),1e-7)

    def test_first_element_slack_and_clipped_branches(self):
        m,e,s=self.fixture();mm=m.mechanical;q=np.array(s.q);v=np.zeros(mm.size);origin=a.w.kinematics(mm,q)[3][0]
        h=a.w.reference_element(mm,q[6],0)[0];q[7:10]=origin+np.array([0.,.9*h,0.])
        F,K,C=tangent.blocks(m,e,q,v)
        np.testing.assert_allclose(F,tangent.force_kernel(compiled.parameters(mm),q,v,e.base.dissipation.strain_viscosity),atol=1e-8)
        # With a slack first element, cable forces have no carrier-attitude port.
        np.testing.assert_array_equal(F[3:6],0.);np.testing.assert_array_equal(K[3:6],0.);np.testing.assert_array_equal(C[3:6],0.)

    def test_scope_and_exact_origin_guard(self):
        m,e,s=self.fixture()
        self.assertFalse(tangent.applicable(m,e,replace(s,mode='free'),()))
        with self.assertRaises(ValueError):tangent.Derivative(m,e,replace(s,isolated=False),(),(120.,145.))
        d=tangent.Derivative(m,e,s,(),(120.,145.))
        with self.assertRaises(ValueError):d.evaluate(0.,np.zeros_like(d.origin),d.origin+1e-9)


if __name__=='__main__':unittest.main()
