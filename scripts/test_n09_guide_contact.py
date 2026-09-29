import unittest
import numpy as np
from scripts import n09_guide_contact as c
from experiments import variational_winding as w


class Tests(unittest.TestCase):
    def fixture(self,n=4):
        m=w.Model(cells=n,outlet=(0.,0.,0.));q,v=w.initial(m,length=2.,stretch=1.01)
        g=(c.Sphere((1.,.25,0.),.3,10000.,.3),)
        return m,q,v,g

    def test_conservative_force_is_full_gradient_including_material(self):
        m,q,v,g=self.fixture();g=(c.Sphere(g[0].center,.3,10000.,0.),);f,h,U,_=c.evaluate(m,q,v,g)
        gradient=[]
        for i in range(m.size):
            d=np.zeros_like(q);d[i]=1e-6
            gradient.append((c.evaluate(m,q+d,v,g)[2]-c.evaluate(m,q-d,v,g)[2])/2e-6)
        np.testing.assert_allclose(f,-np.array(gradient),atol=2e-6,rtol=1e-6)
        self.assertAlmostEqual(f[6],-U/q[6],places=12);self.assertEqual(h,0.)

    def test_sliding_is_passive_with_material_transport(self):
        m,q,v,g=self.fixture();v[6]=.5
        f,h,U,_=c.evaluate(m,q,v,g);elastic=c.evaluate(m,q,v,(c.Sphere(g[0].center,.3,10000.,0.),))[0]
        self.assertGreater(h,0.);self.assertAlmostEqual((f-elastic)@v,-h,places=10)
        v=-v;other=c.evaluate(m,q,v,g)
        np.testing.assert_allclose(other[0]-elastic,-(f-elastic),atol=1e-10);self.assertAlmostEqual(other[1],h)

    def test_world_translation_rotation_covariance(self):
        m,q,v,g=self.fixture();v[6]=.2;f,h,U,info=c.evaluate(m,q,v,g)
        Q=w.rotation(np.array([.1,-.3,.2]))[0];shift=np.array([1.,-.2,.4]);qq=q.copy();vv=v.copy();qq[:3]=shift;qq[3:6]=[.1,-.3,.2]
        for i in range(m.cells):
            k=7+3*i;qq[k:k+3]=Q@q[k:k+3]+shift;vv[k:k+3]=Q@v[k:k+3]
        rotated=(c.Sphere(tuple(Q@np.array(g[0].center)+shift),.3,10000.,.3),)
        F,H,V,I=c.evaluate(m,qq,vv,rotated)
        self.assertAlmostEqual(U,V,places=10);self.assertAlmostEqual(h,H,places=10)
        np.testing.assert_allclose(I['reaction_N'],Q@info['reaction_N'],atol=1e-9)
        np.testing.assert_allclose(F[7:7+3*m.cells].reshape(-1,3),f[7:7+3*m.cells].reshape(-1,3)@Q.T,atol=1e-9)

    def test_fixed_world_reaction_balances_force(self):
        m,q,v,g=self.fixture();v[6]=.5;f,_,_,info=c.evaluate(m,q,v,g)
        total=f[:3]+f[7:7+3*m.cells].reshape(-1,3).sum(axis=0)
        np.testing.assert_allclose(total+info['reaction_N'],0.,atol=1e-12)

    def test_outside_has_exact_zero_force_energy_heat(self):
        m,q,v,g=self.fixture();far=(c.Sphere((1.,3.,0.),.3),)
        f,h,u,_=c.evaluate(m,q,v,far);np.testing.assert_array_equal(f,0.);self.assertEqual(h+u,0.)

    def test_invalid_and_singular_geometry_rejected(self):
        for bad in (-1.,float('nan'),0.):
            with self.assertRaises(ValueError):c.Sphere((0.,0.,0.),bad)
        m,q,v,g=self.fixture(1);node=c.quadrature_rule(8)[0][0];center=(float((node+1)*1.01),0.,0.)
        with self.assertRaises(ValueError):c.evaluate(m,q,v,(c.Sphere(center,.3),))


if __name__=='__main__':unittest.main()
