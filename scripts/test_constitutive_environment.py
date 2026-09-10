import json,unittest
from dataclasses import replace
import numpy as np
from experiments import variational_environment as e,variational_electrical as d,variational_hybrid as h,variational_capture as c,variational_winding as w
from scripts import variational_restart as r
from simulation.src.odm_sim.r30_winding_inputs import reference


class ConstitutiveTests(unittest.TestCase):
    def fixture(self):
        m=d.Model(w.Model(cells=2,ea=100.,dry_mass=40.,person_mass=120.),d.electrical.from_inputs(reference()))
        env=e.Environment(m.mechanical,(),e.dissipation.Parameters(air_density=1.225,strain_viscosity=1.),e.bending.Parameters(.001));s=d.initial(m,stretch=1.01);q=list(s.q);q[8]=.01;return m,env,h.State(replace(s,q=tuple(q)))

    def test_joined_bending_viscosity_and_air_energy_refine(self):
        m,env,s=self.fixture();energy=h.accounted(m,s)+env.potential(s.drive.q);results=[]
        for count,dt in ((20,1e-5),(40,5e-6)):
            end=s
            for _ in range(count):end=h.step(m,end,dt,environment=env)
            self.assertGreater(end.drive.environment_heat,0.);self.assertLess(abs(h.accounted(m,end)+env.potential(end.drive.q)-energy),1e-7);results.append(end)
        np.testing.assert_allclose(results[0].drive.q,results[1].drive.q,atol=1e-8,rtol=0.);np.testing.assert_allclose(results[0].drive.v,results[1].drive.v,atol=1e-6,rtol=0.)

    def test_receiver_attachment_preserves_constitutive_settings(self):
        m,env,s=self.fixture();state=c.State(s,anchor=(1.,0.,0.),crossed=True);attached=c.environment(env,c.Receiver(),state)
        self.assertEqual(attached.dissipation,env.dissipation);self.assertEqual(attached.bending,env.bending);self.assertEqual(len(attached.springs),1)

    def test_restart_cannot_drop_nonzero_law_parameters(self):
        m,env,s=self.fixture();schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False)];packet=r.pack(m,env,s,schedule,dt=1e-5,energy_reference=h.accounted(m,s)+env.potential(s.drive.q))
        mm,ee,ss,*_=r.unpack(r.canonical(packet));self.assertEqual(ee,env);self.assertEqual(h.step(m,s,1e-5,environment=env),h.step(mm,ss,1e-5,environment=ee))
        for key in ('bending','dissipation','self_contact'):
            bad=json.loads(r.canonical(packet));del bad['payload'][key];bad['sha256']=r.digest(bad['payload'])
            with self.assertRaises(ValueError):r.unpack(r.canonical(bad))

    def test_default_environment_is_exact_zero(self):
        m,_,s=self.fixture();env=e.Environment(m.mechanical);force,heat,u=env.evaluate(s.drive.q,s.drive.v)
        np.testing.assert_array_equal(force,0.);self.assertEqual((heat,u),(0.,0.));self.assertEqual(h.step(m,s,1e-5),h.step(m,s,1e-5,environment=env))

    def test_active_self_contact_join_conserves_energy_and_restarts(self):
        from scripts import test_cable_self_contact as fixture
        mm,q,v=fixture.ContactJoinTests().fixture();mm=replace(mm,ea=100.);m=d.Model(mm,d.electrical.from_inputs(reference()));s=h.State(replace(d.initial(m),q=tuple(map(float,q)),v=tuple(map(float,v))))
        env=e.Environment(mm,self_contact=e.self_contact.Parameters(True));energy=h.accounted(m,s)+env.potential(s.drive.q);before=w.evaluate(mm,q,v);ends=[]
        for count,dt in ((4,1e-6),(8,5e-7)):
            end=s
            for _ in range(count):end=h.step(m,end,dt,environment=env)
            self.assertLess(abs(h.accounted(m,end)+env.potential(end.drive.q)-energy),1e-6);after=w.evaluate(mm,end.drive.q,end.drive.v)
            for name in ('momentum','angular_momentum'):np.testing.assert_allclose(after[name],before[name],atol=1e-8)
            ends.append(end)
        np.testing.assert_allclose(ends[0].drive.v,ends[1].drive.v,atol=1e-6,rtol=0.)
        schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False)];packet=r.pack(m,env,ends[0],schedule,dt=1e-6,energy_reference=energy);_,restored,*_=r.unpack(r.canonical(packet));self.assertEqual(restored.self_contact,env.self_contact)


if __name__=='__main__':unittest.main()
