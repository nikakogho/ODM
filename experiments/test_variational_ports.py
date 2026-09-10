import unittest
import numpy as np
from . import variational_winding as w,variational_ports as p


class PortTests(unittest.TestCase):
    def test_internal_impulses_preserve_momenta_and_account_heat(self):
        m=w.Model(outlet=(.1,.2,.1));q,v=w.initial(m);v[6]=.2;v[-1]=-10.
        before=w.evaluate(m,q,v)
        for kind in ('brake','clutch'):
            u,heat,_=p.impulse(m,q,v,kind,10.,.001);after=w.evaluate(m,q,u)
            self.assertGreater(heat,0.);self.assertAlmostEqual(after['energy']+heat,before['energy'],places=10)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-12)

    def test_zero_capacity_exact_identity(self):
        m=w.Model();q,v=w.initial(m);v[:]=np.random.default_rng(5).normal(size=m.size)
        u,heat,stuck=p.impulse(m,q,v,'clutch',0.,.001)
        np.testing.assert_array_equal(u,v);self.assertEqual((heat,stuck),(0.,False))

    def test_combined_static_brake_and_clutch_have_no_creep(self):
        m=w.Model(outlet=(0.,.2,0.));q,v=w.initial(m,stretch=1.01);locked=p.Sticking(m,q,v,clutch=True,brake=True)
        z,u=locked.q,locked.v;energy=w.evaluate(m,q,v)['energy']
        for _ in range(30):z,u=locked.step(z,u,1e-5)
        full=locked.expand(z);vel=locked.mapping(z)@u
        self.assertEqual(full[6],q[6]);self.assertEqual(vel[6],0.);self.assertEqual(vel[-1],0.)
        self.assertLess(abs(w.evaluate(m,full,vel)['energy']-energy),1e-8)
        self.assertTrue(all(np.isfinite(x) for x in locked.reactions(z,u).values()))

    def test_clutch_coordinate_map_preserves_exact_relative_speed(self):
        m=w.Model();q,v=w.initial(m);v[6]=.1;v[-1]=v[6]/p.radius(m,q[6]);locked=p.Sticking(m,q,v,clutch=True)
        z,u=locked.q,locked.v
        for _ in range(20):z,u=locked.step(z,u,1e-5)
        full=locked.expand(z);vel=locked.mapping(z)@u
        self.assertAlmostEqual(float(p.incidence(m,full,'clutch')@vel),0.,places=14)
        self.assertTrue(np.isfinite(locked.reactions(z,u)['clutch']))

    def test_unsynchronized_sticking_rejected(self):
        m=w.Model();q,v=w.initial(m);v[6]=1.
        with self.assertRaises(ValueError):p.Sticking(m,q,v,brake=True)


if __name__=='__main__':unittest.main()
