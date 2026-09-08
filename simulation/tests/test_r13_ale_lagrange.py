import unittest
import numpy as np
from simulation.src.odm_sim import r13_ale_lagrange as m


class ALELagrangeTests(unittest.TestCase):
    def test_slipping_capstan_exchanges_work_without_changing_total_momentum(self):
        model=m.Model(mu_static=.3,mu_kinetic=.2)
        s=m.State((0.,1.02,2.04,1.,0.),(0.,0.,0.,0.,2.)); initial=m.evaluate(model,s)
        for _ in range(100): s=m.step(model,s,1e-5)
        final=m.evaluate(model,s)
        self.assertGreater(s.contact_heat,0.)
        self.assertLess(abs(final['energy']+s.contact_heat-initial['energy']),1e-7)
        self.assertLess(abs(final['linear_momentum']-initial['linear_momentum']),1e-9)
        self.assertNotEqual(s.q[3],1.)

    def test_uniform_translation_through_stationary_guide(self):
        model=m.Model(); stretch=1.01; velocity=.2
        s=m.State((0.,stretch,2*stretch,1.,0.),(velocity,0.,velocity,-velocity/stretch,0.))
        tension=model.ea*(stretch-1)
        row=m.evaluate(model,s,(-tension,0.,tension,0.,0.))
        self.assertLess(np.max(abs(row['acceleration'])),1e-12)

    def test_complex_mass_derivative_and_potential_gradient(self):
        model=m.Model(); q=np.array((0.,1.1,2.23,.9,.2)); analytic=m.mass_derivatives(model,q)
        _,gradient=m.potential(model,q); epsilon=1e-6
        for k in range(5):
            plus=q.copy(); minus=q.copy(); plus[k]+=epsilon; minus[k]-=epsilon
            numeric=(m.mass(model,plus)-m.mass(model,minus))/(2*epsilon)
            self.assertLess(np.max(abs(numeric-analytic[:,:,k])),1e-9)
            self.assertAlmostEqual((m.potential(model,plus)[0]-m.potential(model,minus)[0])/(2*epsilon),gradient[k],places=7)

    def test_random_power_identity_and_positive_inertia(self):
        rng=np.random.default_rng(1340); model=m.Model()
        for _ in range(200):
            cut=float(rng.uniform(.2,1.8)); left=cut*rng.uniform(.9,1.1); right=(2-cut)*rng.uniform(.9,1.1)
            s=m.State((0.,float(left),float(left+right),cut,0.),tuple(map(float,rng.normal(size=5))))
            force=tuple(map(float,rng.normal(size=5))); row=m.evaluate(model,s,force)
            self.assertGreater(np.min(np.linalg.eigvalsh(row['mass'])),0.)
            self.assertLess(abs(row['energy_rate']-row['power']),1e-10)

    def test_closed_material_energy_momentum_refinement(self):
        model=m.Model(); start=m.State((0.,1.02,2.03,1.,0.),(.1,0.,-.1,.05,0.)); initial=m.evaluate(model,start)
        errors=[]
        for dt in (.0001,.00005,.000025):
            s=start
            for _ in range(round(.005/dt)): s=m.step(model,s,dt)
            row=m.evaluate(model,s)
            errors.append(abs(row['energy']-initial['energy']))
            self.assertLess(abs(row['linear_momentum']-initial['linear_momentum']),1e-9)
            self.assertEqual(row['material_mass'],initial['material_mass'])
        self.assertLess(max(errors),1e-8)
        self.assertLess(errors[-1],max(1e-12,errors[0]*.1))


if __name__=='__main__': unittest.main()
