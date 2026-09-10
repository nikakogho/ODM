from dataclasses import replace
import unittest
import numpy as np
from . import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e,variational_compiled as c
from simulation.src.odm_sim.r30_winding_inputs import reference


class HarnessTests(unittest.TestCase):
    def model(self):return d.Model(w.Model(dry_mass=40.,person_mass=120.,ea=100.,outlet=(0.,.2,.1)),d.electrical.from_inputs(reference()))

    def straps(self,m):
        return e.Environment(m,tuple(e.Spring(e.Point('upper',(x,y,.0)),e.Point('person',(x,y,.0)),.25,1000.,10.,'tension') for x,y in ((-.15,.2),(.15,.2),(-.15,-.2),(.15,-.2))))

    def test_uncoupled_person_mass_is_not_rigidly_added_to_chassis(self):
        m=self.model().mechanical;q,v=w.initial(m);f=np.zeros(m.size);f[0]=40.;row=w.evaluate(m,q,v,f)
        self.assertEqual(row['total_mass'],160.+m.hook_mass+m.density*m.total_length)
        np.testing.assert_array_equal(row['acceleration'][m.size-8:m.size-2],np.zeros(6))
        self.assertGreater(row['acceleration'][0],.9)

    def test_person_attachment_jacobian(self):
        m=self.model().mechanical;q,v=w.initial(m);q[-5:-2]=(.2,.1,-.2);v=np.random.default_rng(4).normal(size=m.size)
        p=e.Point('person',(.2,.4,.1));x,j=e.point(m,q,p)
        numeric=(e.point(m,q+1e-6*v,p)[0]-e.point(m,q-1e-6*v,p)[0])/2e-6
        np.testing.assert_allclose(j@v,numeric,atol=1e-9)

    def test_harness_transfers_force_with_equal_opposite_reaction(self):
        m=self.model().mechanical;q,v=w.initial(m);env=self.straps(m);f,heat=env(q,v)
        np.testing.assert_allclose(f[:3],-f[-8:-5],atol=1e-12)
        self.assertGreater(np.linalg.norm(f[:3]),0.)
        row=w.evaluate(m,q,v,f)
        self.assertLess(row['acceleration'][1],0.);self.assertGreater(row['acceleration'][-7],0.)
        shifted=replace(m,person_position=(.1,-.3,.15));q2,_=w.initial(shifted)
        self.assertGreater(np.linalg.norm(env(q2,v)[0]-f),1.)

    def test_harness_dynamic_energy_and_momentum(self):
        m=self.model();env=self.straps(m.mechanical);s=h.State(d.initial(m));before=w.evaluate(m.mechanical,s.drive.q,s.drive.v)
        energy=h.accounted(m,s)+env.potential(s.drive.q)
        for _ in range(10):s=h.step(m,s,1e-4,environment=env,clutch_capacity=10.,brake_capacity=10.)
        after=w.evaluate(m.mechanical,s.drive.q,s.drive.v)
        self.assertGreater(s.drive.environment_heat,0.)
        self.assertLess(abs(h.accounted(m,s)+env.potential(s.drive.q)-energy),1e-7)
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)

    def test_compiled_matches_full_derivative_oracle_with_person(self):
        rng=np.random.default_rng(901)
        for lower in (0.,20.):
            m=replace(self.model().mechanical,lower_mass=lower,gravity=(.1,-9.81,.2));q,v=w.initial(m,stretch=1.001)
            q[3:6]=rng.normal(0,.1,3);q[-5:-2]=rng.normal(0,.1,3);v[:]=rng.normal(0,.1,m.size);f=rng.normal(size=m.size)
            row=w.evaluate(m,q,v,f);acc,mass=c.evaluate_raw(c.parameters(m),q,v,f)
            np.testing.assert_allclose(acc,row['acceleration'],atol=2e-8,rtol=2e-9)
            self.assertAlmostEqual(float(w.kinetic(m,q,v)),float(.5*v@mass@v),places=10)

    def test_person_input_domains(self):
        with self.assertRaises(ValueError):w.Model(person_mass=-1.)
        with self.assertRaises(ValueError):w.Model(person_inertia=(1.,1.,10.))
        m=self.model().mechanical;q,v=w.initial(m);q[-5]=np.pi
        with self.assertRaises(ValueError):w.validate(m,q,v)


if __name__=='__main__':unittest.main()
