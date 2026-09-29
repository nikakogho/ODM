import unittest
from dataclasses import replace
import numpy as np
from scripts import n09_moving_guide as g,n09_guide_contact as fixed,n09_transport as transport


class Tests(unittest.TestCase):
    def fixture(self,body='upper'):
        _,m,env,s,_,_=transport.fixture('straight_payout',4)
        q=np.array(s.drive.q);v=np.array(s.drive.v);p=g.w.kinematics(m.mechanical,q)[3][0]
        center=p+np.array([3.,.2,0.])
        if body=='upper':center=g.w.rotation(q[3:6])[0].T@(center-q[:3])
        return m.mechanical,q,v,g.Guide(body,tuple(center),.7,500.,.2)

    def test_fixed_world_limit_exact(self):
        m,q,v,guide=self.fixture('world');sphere=fixed.Sphere(guide.center,guide.radius,guide.stiffness,guide.friction)
        a=g.evaluate(m,q,v,(guide,));b=fixed.evaluate(m,q,v,(sphere,))
        self.assertGreater(a[2],0.)
        for i in range(3):np.testing.assert_allclose(a[i],b[i],atol=1e-13,rtol=1e-13)
        np.testing.assert_allclose(a[3]['owner_reaction_N'][0],b[3]['reaction_N'],atol=1e-13)

    def test_elastic_gradient_includes_owner_and_material_measure(self):
        m,q,v,guide=self.fixture();guide=replace(guide,friction=0.)
        q[3:6]+=[.01,-.01,.01];f,_,energy,_=g.evaluate(m,q,v,(guide,));h=1e-6;gradient=[]
        self.assertGreater(energy,0.)
        for i in range(m.size):
            d=np.eye(m.size)[i]*h
            gradient.append((g.evaluate(m,q+d,v,(guide,))[2]-g.evaluate(m,q-d,v,(guide,))[2])/(2*h))
        np.testing.assert_allclose(f,-np.array(gradient),atol=2e-7,rtol=2e-7)

    def test_internal_action_reaction_and_power_for_both_transport_directions(self):
        m,q,v,guide=self.fixture();elastic=g.evaluate(m,q,np.zeros_like(v),(guide,))[0]
        rng=np.random.default_rng(14)
        for sign in (-1,1):
            v=rng.normal(0,.1,m.size);v[6]=sign*.5
            f,heat,_,_=g.evaluate(m,q,v,(guide,))
            self.assertGreater(heat,0.);self.assertAlmostEqual(float((f-elastic)@v)+heat,0.,delta=1e-10)
            net=f[:3]+f[7:7+3*m.cells].reshape(-1,3).sum(axis=0)
            np.testing.assert_allclose(net,0.,atol=1e-10)

    def test_comoving_translation_and_rotation_have_no_sliding_heat(self):
        m,q,_,guide=self.fixture();v=np.zeros(m.size);velocity=np.array([.2,-.3,.1]);omega=np.array([.1,.2,.05])
        v[:3]=velocity;v[3:6]=np.linalg.solve(g.w.rotation(q[3:6])[1],omega)
        points=g.w.kinematics(m,q)[3]
        for i in range(m.cells):v[7+3*i:10+3*i]=velocity+np.cross(omega,points[i+1]-q[:3])
        f,heat,energy,_=g.evaluate(m,q,v,(guide,));self.assertGreater(energy,0.)
        self.assertAlmostEqual(heat,0.,delta=1e-20);self.assertAlmostEqual(float(f@v),0.,delta=1e-10)

    def test_person_owner_and_invalid_inputs(self):
        m,q,v,guide=self.fixture();center=g.w.rotation(q[-5:-2])[0].T@(g.owner(m,q,guide)[0]-q[-8:-5])
        person=replace(guide,body='person',center=tuple(center));f,heat,_,_=g.evaluate(m,q,v,(person,))
        np.testing.assert_allclose(f[-8:-5]+f[7:7+3*m.cells].reshape(-1,3).sum(axis=0),0.,atol=1e-10)
        self.assertGreaterEqual(heat,0.)
        with self.assertRaises(ValueError):replace(guide,body='hook')
        with self.assertRaises(ValueError):replace(guide,radius=-1.)
        with self.assertRaises(ValueError):g.evaluate(m,q,v,(guide,),order=2)

    def test_material_slip_still_dissipates_when_mesh_is_stationary(self):
        m,q,v,guide=self.fixture();v[:]=0.;v[6]=.5
        _,heat,energy,_=g.evaluate(m,q,v,(guide,))
        self.assertGreater(energy,0.);self.assertGreater(heat,0.)

    def test_owned_rhs_conserves_total_energy_with_free_moving_owner(self):
        _,m,base,state,_,_=transport.fixture('straight_payout',4)
        _,q,v,guide=self.fixture();v[:]=np.random.default_rng(8).normal(0,.02,len(v));v[6]=.3
        state=replace(state,drive=replace(state.drive,q=tuple(map(float,q)),v=tuple(map(float,v))))
        env=g.Environment(base,(guide,));a=transport.a
        origin,rhs,finish=a.d.interval(m,state.drive,environment=env,isolated=True,clutch_capacity=0.,brake_capacity=0.)
        rate=rhs(origin);h=1e-7
        def energy(z):return a.energy(m,env,replace(state,drive=finish(z,0.,check=False)))
        derivative=(energy(origin+h*rate)-energy(origin-h*rate))/(2*h)
        self.assertLess(abs(derivative),.002)


if __name__=='__main__':unittest.main()
