import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_free_tangent as t,n09_transport as transport,variational_dissipation as viscosity


class Tests(unittest.TestCase):
    def fixture(self):
        _,m,env,s,fixed,_=transport.fixture('straight_payout',2,viscosity=20.)
        q=np.array(s.drive.q);v=np.array(s.drive.v);origin=t.a.w.kinematics(m.mechanical,q)[3][0]
        for i in range(2):q[7+3*i:10+3*i]=origin+np.array([4.004*(i+1),.001*(i+1),0.])
        return m,env,replace(s.drive,q=tuple(q),v=tuple(v)),fixed

    def test_force_matches_owned_elastic_and_viscous_ports(self):
        m,e,s,fixed=self.fixture();q=np.array(s.q);v=np.array(s.v)
        _,du=t.a.w.derivatives(m.mechanical,q)
        fv=viscosity.evaluate_reference(m.mechanical,q,v,e.dissipation)[0]
        F,_,_=t.cable_port(m,e,q,v)
        np.testing.assert_allclose(F,-du+fv,atol=1e-8,rtol=1e-9)

    def test_force_tangent_includes_payout_and_clipped_branch(self):
        m,e,s,fixed=self.fixture();q=np.array(s.q);active=[i for i in range(m.mechanical.size) if i not in fixed]
        for rate in (.5,200.):
            v=np.array(s.v);v[6]=rate;F,K,C=t.cable_port(m,e,q,v);h=1e-6
            for i in active:
                delta=np.eye(len(q))[i]*h
                k=(t.cable_port(m,e,q+delta,v,False)[0]-t.cable_port(m,e,q-delta,v,False)[0])/(2*h)
                c=(t.cable_port(m,e,q,v+delta,False)[0]-t.cable_port(m,e,q,v-delta,False)[0])/(2*h)
                np.testing.assert_allclose(K[active,i],k[active],atol=.001,rtol=1e-6)
                np.testing.assert_allclose(C[active,i],c[active],atol=1e-6,rtol=1e-6)

    def test_full_free_jacobian_matches_smooth_owned_rhs(self):
        m,e,s,fixed=self.fixture();origin,rhs,_=t.a.d.interval(m,s,isolated=True,clutch_capacity=0.,brake_capacity=0.,environment=e,fixed=fixed)
        derivative=t.Derivative(m,e,s,fixed);z=np.zeros_like(origin)
        exact=derivative.evaluate(0.,z,origin)
        measured=t.numerical.evaluate(lambda time,x:rhs(origin+x),0.,z,origin,1e-6)
        np.testing.assert_allclose(exact,measured,atol=.02,rtol=1e-5)
        self.assertLess(np.linalg.norm(exact-measured)/np.linalg.norm(measured),1e-7)
        with self.assertRaises(ValueError):t.Derivative(m,e,replace(s,mode='both'),fixed)

    def test_loaded_moving_body_jacobian_and_evaluation_accounting(self):
        from scripts import n09_supported_stress as stress
        _,m,e,state,fixed,_,_=stress.fixture('brake_release',4);s=replace(state.drive,mode='free')
        origin,rhs,_=t.a.d.interval(m,s,isolated=True,clutch_capacity=0.,brake_capacity=0.,environment=e,fixed=fixed)
        saved=rhs(origin).copy();derivative=t.Derivative(m,e,s,fixed);count=[]
        actual=derivative.evaluate(0.,np.zeros_like(origin),origin,before_call=lambda time:count.append(time))
        expected=t.numerical.evaluate(lambda time,z:rhs(origin+z),0.,np.zeros_like(origin),origin,1e-6)
        np.testing.assert_allclose(actual,expected,atol=.05,rtol=1e-5)
        self.assertEqual(len(count),2*len(origin));np.testing.assert_array_equal(saved,rhs(origin))


if __name__=='__main__':unittest.main()
