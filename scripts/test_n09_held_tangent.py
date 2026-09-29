import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_held_tangent as tangent,n09_supported_stress as stress,physical_increment_jacobian as jac
from scripts import n09_mesh_contract as mesh


class Tests(unittest.TestCase):
    def test_owned_rolling_guide_tangent_and_call_accounting(self):
        from work.n09_route_development.rolling_probe import fixture
        _,m,env,s,fixed,_=fixture(8);mm=m.mechanical;v=np.array(s.drive.v);v[mm.guide_index]=10.;s=replace(s,drive=replace(s.drive,v=tuple(v)))
        self.assertTrue(tangent.applicable(m,env,s.drive,fixed))
        origin,rhs,_=stress.a.d.interval(m,s.drive,environment=env,fixed=fixed,isolated=True,_event_probe=True)
        calls=[];active,K,C=tangent.mechanical_blocks(m,env,s.drive,fixed,before_contact=lambda:calls.append(1));n=len(active)
        J=jac.evaluate(lambda time,z:rhs(origin+z),0.,np.zeros_like(origin),origin,1e-7)
        self.assertEqual(len(calls),4*n)
        np.testing.assert_allclose(K,J[n:2*n,:n],rtol=2e-5,atol=.5)
        np.testing.assert_allclose(C,J[n:2*n,n:2*n],rtol=2e-5,atol=.5)
        self.assertLess(np.linalg.norm(K-J[n:2*n,:n])/np.linalg.norm(K),1e-6)

    def test_axial_tangent_finite_difference_including_clip(self):
        edge=np.array([.3,.5,-.2]);dv=np.array([.1,-.2,.4]);length=np.linalg.norm(edge)
        for speed in (dv,-100*edge):
            k,c=tangent.load_tangent(edge,speed,300.,50.,10.,clip='tension')
            def load(x,v):
                ell=np.linalg.norm(x);n=x/ell
                return max(0.,50.+300.*(ell-length)+10.*(n@v))*n
            h=1e-6;K=np.column_stack([(load(edge+np.eye(3)[i]*h,speed)-load(edge-np.eye(3)[i]*h,speed))/(2*h) for i in range(3)])
            C=np.column_stack([(load(edge,speed+np.eye(3)[i]*h)-load(edge,speed-np.eye(3)[i]*h))/(2*h) for i in range(3)])
            np.testing.assert_allclose(k,K,atol=1e-7,rtol=1e-8);np.testing.assert_allclose(c,C,atol=1e-7,rtol=1e-8)

    def test_held_mass_is_constant_on_allowed_coordinates(self):
        _,m,env,s,fixed,_,_=stress.fixture('sway',4);mm=m.mechanical
        system=stress.a.d.ports.Sticking(mm,np.array(s.drive.q),np.array(s.drive.v),clutch=True,brake=True,fixed=fixed)
        mass=system.mass(system.q);z=system.q+np.random.default_rng(2).normal(0,.001,system.size)
        np.testing.assert_allclose(mass,system.mass(z),atol=1e-13,rtol=1e-13)

    def test_full_mechanical_blocks_match_owned_rhs(self):
        for kind,partition in (('stop',None),('sway',None),('stop',mesh.outlet_refined(2,2,.15,.3,19.9))):
            _,m,env,s,fixed,_,_=stress.fixture(kind,4,partition=partition)
            origin,rhs,finish=stress.a.d.interval(m,s.drive,environment=env,fixed=fixed,isolated=True,_event_probe=True)
            active,K,C=tangent.mechanical_blocks(m,env,s.drive,fixed);n=len(active)
            # Use the established physical-coordinate scale, not smaller
            # perturbations that amplify cancellation in the large nodal forces.
            J=jac.evaluate(lambda t,z:rhs(origin+z),0.,np.zeros_like(origin),origin,1e-6)
            # Absolute derivative error grows with the high-frequency stiffness;
            # compare both entrywise and norm, without a trajectory claim.
            np.testing.assert_allclose(K,J[n:2*n,:n],atol=.02,rtol=1e-5)
            np.testing.assert_allclose(C,J[n:2*n,n:2*n],atol=.02,rtol=1e-5)
            self.assertLess(np.linalg.norm(K-J[n:2*n,:n])/np.linalg.norm(K),1e-7)

    def test_rejects_free_material_rotation_and_air(self):
        _,m,env,s,fixed,_,_=stress.fixture('stop',2)
        self.assertFalse(tangent.applicable(m,env,replace(s.drive,mode='free'),fixed))
        self.assertFalse(tangent.applicable(m,env,s.drive,tuple(i for i in fixed if i!=3)))
        self.assertFalse(tangent.applicable(m,replace(env,dissipation=replace(env.dissipation,air_density=1.225)),s.drive,fixed))

    def test_prepared_cache_checks_constant_coordinates_and_current_column(self):
        _,m,env,s,fixed,_,_=stress.fixture('stop',4);p=tangent.Prepared(m,env,s.drive,fixed)
        actual=tangent.mechanical_blocks(m,env,s.drive,fixed,p);fresh=tangent.mechanical_blocks(m,env,s.drive,fixed)
        np.testing.assert_array_equal(actual[1],fresh[1]);np.testing.assert_array_equal(actual[2],fresh[2])
        q=np.array(s.drive.q);q[6]+=.001
        with self.assertRaises(ValueError):tangent.mechanical_blocks(m,env,replace(s.drive,q=tuple(q)),fixed,p)
        origin,rhs,_=stress.a.d.interval(m,s.drive,environment=env,fixed=fixed,isolated=True,_event_probe=True);n=len(actual[0]);delta=np.zeros_like(origin);delta[2*n]=1e-4
        measured=(rhs(origin+delta)-rhs(origin-delta))/(2e-4)
        np.testing.assert_allclose(p.current_column,measured[n:2*n],atol=1e-7,rtol=1e-8)


if __name__=='__main__':unittest.main()
