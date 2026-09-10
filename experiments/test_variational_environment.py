from dataclasses import replace
import unittest
import numpy as np
from . import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference


class EnvironmentTests(unittest.TestCase):
    def model(self):return d.Model(w.Model(ea=100.,dry_mass=80.,lower_mass=80.,outlet=(0.,.2,.1)),d.electrical.from_inputs(reference()))

    def test_attachment_jacobians_match_finite_difference(self):
        m=self.model().mechanical;q,v=w.initial(m);q[3:6]=(.2,-.1,.05);q[-5:-2]=(-.1,.2,.1)
        v=np.random.default_rng(5).normal(size=m.size)
        for body in ('upper','lower','hook','world'):
            p=e.Point(body,(.1,.2,-.1) if body!='hook' else (0.,0.,0.));x,j=e.point(m,q,p)
            numeric=(e.point(m,q+1e-6*v,p)[0]-e.point(m,q-1e-6*v,p)[0])/2e-6
            np.testing.assert_allclose(j@v,numeric,atol=1e-9)

    def test_force_is_potential_gradient_and_damping_is_passive(self):
        m=self.model().mechanical;q,v=w.initial(m);v=np.random.default_rng(8).normal(size=m.size)
        for mode,rest in (('both',.5),('tension',.5),('compression',2.)):
            spring=e.Spring(e.Point('upper',(.1,.3,.2)),e.Point('hook'),rest,300.,5.,mode)
            force,heat,potential=spring.evaluate(m,q,v)
            grad=np.zeros(m.size)
            for i in range(m.size):
                delta=np.eye(m.size)[i]*1e-4
                grad[i]=(-spring.evaluate(m,q+2*delta,v)[2]+8*spring.evaluate(m,q+delta,v)[2]-8*spring.evaluate(m,q-delta,v)[2]+spring.evaluate(m,q-2*delta,v)[2])/12e-4
            self.assertGreaterEqual(heat,0.);self.assertAlmostEqual(float(force@v+grad@v+heat),0.,places=7)

    def test_internal_launcher_preserves_momenta_and_total_energy(self):
        m=self.model();s=h.State(d.initial(m));env=e.Environment(m.mechanical,(e.Spring(e.Point('upper',(0.,.2,.1)),e.Point('hook'),1.2,100.,1.,'compression'),))
        before=w.evaluate(m.mechanical,s.drive.q,s.drive.v);energy=h.accounted(m,s)+env.potential(s.drive.q)
        for _ in range(10):s=h.step(m,s,.0001,environment=env)
        self.assertGreater(s.drive.v[7+3*(m.mechanical.cells-1)],0.)
        self.assertLess(abs(h.accounted(m,s)+env.potential(s.drive.q)-energy),1e-7)
        after=w.evaluate(m.mechanical,s.drive.q,s.drive.v)
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)

    def test_external_force_changes_static_port_selection(self):
        m=self.model();s=d.initial(m)
        def force(q,v):
            f=np.zeros(m.mechanical.size);f[6]=100.;return f,0.
        a=h.select(m,s,(0.,.1));b=h.select(m,s,(0.,.1),environment=force)
        self.assertEqual(a[1],0);self.assertNotEqual(b[1],0)

    def test_invalid_attachment_and_coincident_direction_rejected(self):
        m=self.model().mechanical;q,v=w.initial(m)
        with self.assertRaises(ValueError):e.Point('hook',(1.,0.,0.))
        with self.assertRaises(ValueError):e.Spring(e.Point('upper'),e.Point('upper'),1.,1.).evaluate(m,q,v)
        with self.assertRaises(ValueError):e.Spring(e.Point('upper'),e.Point('world'),-1.,1.)


if __name__=='__main__':unittest.main()
