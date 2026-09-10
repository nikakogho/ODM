from dataclasses import replace
import unittest
import numpy as np
from experiments import variational_winding as w
from scripts import variational_dissipation as d


class DissipationTests(unittest.TestCase):
    def test_zero_coefficients_are_exact_identity(self):
        m=w.Model();q,v=w.initial(m,stretch=1.1);v[:]=1.
        f,a,s=d.evaluate(m,q,v,d.Parameters(0.,0.,0.,0.,0.));np.testing.assert_array_equal(f,np.zeros(m.size));self.assertEqual(a+s,0.)

    def test_both_ports_are_passive_in_seeded_moving_states(self):
        rng=np.random.default_rng(42)
        for n in (2,4,8):
            m=w.Model(cells=n);q,v=w.initial(m,stretch=1.01);v[:]=rng.normal(size=m.size);q[3:6]=(.1,.02,-.03)
            f,a,s=d.evaluate(m,q,v,d.Parameters(strain_viscosity=6.))
            self.assertGreaterEqual(a,0.);self.assertGreaterEqual(s,0.);self.assertAlmostEqual(float(f@v+a+s),0.,places=9)

    def test_alternating_node_velocity_is_not_zero_drag(self):
        m=w.Model(cells=4);q,v=w.initial(m)
        for i in range(m.cells):v[8+3*i]=(-1.)**i
        f,heat,_=d.evaluate(m,q,v,d.Parameters());self.assertGreater(heat,0.);self.assertLess(f@v,0.)

    def test_material_payout_velocity_is_included(self):
        m=w.Model();q,v=w.initial(m);v[6]=1.
        f,heat,_=d.evaluate(m,q,v,d.Parameters());self.assertGreater(heat,0.);self.assertLess(f[6],0.)

    def test_uniform_flow_quadrature_and_mesh_agree(self):
        results=[]
        for n in (2,4,8):
            m=w.Model(cells=n);q,v=w.initial(m);v[:3]=(0.,1.,0.)
            for i in range(n):v[7+3*i:10+3*i]=(0.,1.,0.)
            results.append(d.evaluate(m,q,v,d.Parameters())[1])
        np.testing.assert_allclose(results,results[0],atol=1e-14)
        self.assertAlmostEqual(results[0],.5*1.225*(1.2*m.diameter+.001))

    def test_viscosity_does_not_create_compressive_force(self):
        m=w.Model();q,v=w.initial(m,stretch=1.001);v[6]=10.
        f,air,heat=d.evaluate(m,q,v,d.Parameters(0.,0.,0.,0.,100.))
        self.assertGreaterEqual(heat,0.);self.assertAlmostEqual(f@v+heat,0.,places=8)
        q,v=w.initial(m,stretch=.99);v[6]=10.;f,_,heat=d.evaluate(m,q,v,d.Parameters(0.,0.,0.,0.,100.));self.assertEqual(heat,0.);np.testing.assert_array_equal(f,np.zeros(m.size))


if __name__=='__main__':unittest.main()
