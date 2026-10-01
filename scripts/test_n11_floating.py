import json,unittest
from pathlib import Path
import numpy as np
from work import n11_coupled_static as static,n11_floating_modes as floating,n11_floating_nonlinear as nonlinear,n11_floating_release as release,n11_midpoint_release as midpoint


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path('work/n11-light-sections-v1/50x3');cls.s=static.Model(json.loads((p/'input.json').read_bytes()),json.loads((p/'design.json').read_bytes()),json.loads(static.route.DETAIL.read_bytes()),1e8,1e6)
        cls.r=cls.s.solve();cls.m=floating.Model(cls.s,cls.r);cls.ode=nonlinear.Dynamics(cls.m)

    def test_owned_mass_and_unconstrained_equilibrium(self):
        self.assertAlmostEqual(self.m.mass,self.s.payload_mass,places=9)
        self.assertEqual(self.m.size,12+self.s.n)
        F=self.m.evaluate(np.zeros(self.m.size))['force'];self.assertLess(max(abs(F)),1e-5)

    def test_symmetric_positive_metric(self):
        n=self.m.size;q=np.zeros(n);q[3:6]=[.02,-.03,.01];q[9:12]=[-.01,.02,.01]
        M,b=self.ode.metric_bias(q,np.zeros(n));self.assertGreater(min(np.linalg.eigvalsh(M)),0.)
        np.testing.assert_allclose(M,M.T,atol=1e-12);np.testing.assert_allclose(b,0.,atol=1e-12)

    def test_conservative_force_is_negative_potential_gradient(self):
        n=self.m.size;rng=np.random.default_rng(41);q=rng.normal(size=n)*1e-7;direction=rng.normal(size=n);h=1e-7
        F=self.m.evaluate(q,False)['force'];dU=(self.m.evaluate(q+h*direction,False)['potential']-self.m.evaluate(q-h*direction,False)['potential'])/(2*h)
        self.assertAlmostEqual(dU,-F@direction,delta=2e-5)

    def test_geometric_bias_matches_independent_metric_differentiation(self):
        n=self.m.size;rng=np.random.default_rng(50);q=rng.normal(size=n)*.0001;v=rng.normal(size=n)*.001;h=1e-5
        M,bias=self.ode.metric_bias(q,v)
        def metric(x):return self.ode.metric_bias(x,np.zeros(n))[0]
        Mdot=(metric(q+h*v)-metric(q-h*v))/(2*h);grad=np.zeros(n)
        for j in range(n):
            delta=np.zeros(n);delta[j]=h;grad[j]=.5*v@((metric(q+delta)-metric(q-delta))/(2*h))@v
        np.testing.assert_allclose(bias,Mdot@v-grad,atol=1e-8,rtol=1e-5)

    def test_instantaneous_energy_closure_including_damping(self):
        n=self.m.size;rng=np.random.default_rng(11);q=rng.normal(size=n)*1e-7;v=rng.normal(size=n)*.0001;y=np.r_[q,v,0.]
        dydt=self.ode.rhs(0.,y);h=1e-6
        derivative=(self.ode.energy(y+h*dydt)-self.ode.energy(y-h*dydt))/(2*h)
        self.assertLess(abs(derivative),2e-5)

    def test_slack_law_never_compresses_straps(self):
        q=np.zeros(self.m.size);q[6:9]=self.r['state']['eyes'][0]-(self.m.person_center+self.m.Rperson@self.s.anchors[0])
        # Avoid exact coincidence, whose line direction is undefined.
        q[6]+=.001;r=self.m.evaluate(q,False)
        self.assertEqual(r['tensions'][0],0.);self.assertTrue((r['tensions']>=0).all())

    def test_midpoint_restart_and_heat_balance_against_scalar_oscillator(self):
        M=np.array([[2.]]);K=np.array([[8.]]);D=np.array([[.2]]);seed=np.array([.1,0.]);r,A=release.propagate(M,K,D,seed,.001,1000,restart_at=500)
        y=r['final'];self.assertTrue(r['replay_exact'])
        self.assertAlmostEqual(.5*y[0]**2*8+.5*y[1]**2*2+r['heat_J'],.5*.1**2*8,places=12)

    def test_nonlinear_midpoint_restart_is_deterministic(self):
        class Cubic:
            def rhs(self,t,y):return -20*y**3
        seed=np.array([1.]);A=np.array([[-60.]])
        a=midpoint.Stepper(Cubic(),A,.1);b=midpoint.Stepper(Cubic(),A,.1)
        ya,_=a.advance(seed);yb,_=b.advance(np.array(json.loads(json.dumps(seed.tolist()))))
        np.testing.assert_array_equal(ya,yb);np.testing.assert_array_equal(seed,[1.]);self.assertLess(abs(ya[0]),1.)

    def test_bad_midpoint_rhs_never_accepts_a_state(self):
        class Broken:
            def rhs(self,t,y):return np.full_like(y,float('nan'))
        seed=np.array([1.]);step=midpoint.Stepper(Broken(),np.zeros((1,1)),.1)
        with self.assertRaises(RuntimeError):step.advance(seed)
        np.testing.assert_array_equal(seed,[1.])


if __name__=='__main__':unittest.main()
