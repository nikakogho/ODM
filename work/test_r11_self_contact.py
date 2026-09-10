from dataclasses import replace
import unittest
import numpy as np
from . import r11_self_contact as c


class SelfContactTests(unittest.TestCase):
    def points(self):return np.array(((0.,0.,0.),(.1,0.,0.),(0.,.004,0.),(.1,.004,0.)))

    def test_potential_gradient_all_coordinates(self):
        m=c.Model(damping=0.);p=self.points();p[2:,2]=(.0001,.0002);v=np.zeros_like(p)
        row=c.pair(m,p,v,(.1,.1))
        for i in range(4):
            for j in range(3):
                a=p.copy();b=p.copy();a[i,j]+=1e-7;b[i,j]-=1e-7
                grad=(c.pair(m,a,v,(.1,.1))['energy']-c.pair(m,b,v,(.1,.1))['energy'])/2e-7
                self.assertAlmostEqual(grad,-row['force'][i,j],places=5)

    def test_force_moment_and_heat_power(self):
        m=c.Model();p=self.points();v=np.array(((0.,1.,0.),(0.,1.,0.),(0.,-1.,0.),(0.,-1.,0.)))
        r=c.pair(m,p,v,(.1,.1));elastic=c.pair(replace(m,damping=0.),p,v,(.1,.1))
        np.testing.assert_allclose(r['force'].sum(axis=0),0.,atol=1e-13)
        np.testing.assert_allclose(np.cross(p,r['force']).sum(axis=0),0.,atol=1e-13)
        self.assertAlmostEqual(float(np.sum((r['force']-elastic['force'])*v)),-r['loss'],places=12)
        self.assertGreater(r['loss'],0.)

    def test_rotation_translation_boost_and_segment_exchange(self):
        m=c.Model();p=self.points();v=np.arange(12).reshape(4,3)*.01
        q,_=np.linalg.qr(np.random.default_rng(7).normal(size=(3,3)))
        r=c.pair(m,p,v,(.1,.1));s=c.pair(m,p@q+4.,v@q+3.,(.1,.1))
        np.testing.assert_allclose(s['force'],r['force']@q,atol=1e-10)
        self.assertAlmostEqual(r['energy'],s['energy'],places=11);self.assertAlmostEqual(r['loss'],s['loss'],places=10)
        perm=[2,3,0,1];s=c.pair(m,p[perm],v[perm],(.1,.1))
        np.testing.assert_allclose(s['force'],r['force'][perm],atol=1e-12)

    def test_parallel_pair_exact_quadrature(self):
        p=self.points();v=np.zeros_like(p)
        for order in (2,4,8,16):
            m=c.Model(order=order);r=c.pair(m,p,v,(.1,.1))
            self.assertAlmostEqual(r['energy'],.5*.1*m.stiffness*.001**2,places=14)
            self.assertAlmostEqual(sum(r['force'][:2,1]),-.1*m.stiffness*.001,places=12)

    def test_separating_contact_never_attracts(self):
        p=self.points();v=np.zeros_like(p);v[:2,1]=-100.;v[2:,1]=100.
        r=c.pair(c.Model(),p,v,(.1,.1));np.testing.assert_array_equal(r['force'],0.)
        self.assertGreater(r['loss'],0.)

    def test_disjoint_and_invalid_geometries(self):
        p=self.points();p[2:,1]=1.;v=np.zeros_like(p)
        self.assertEqual(c.pair(c.Model(),p,v,(.1,.1))['energy'],0.)
        p[2:]=p[:2]
        with self.assertRaises(ValueError):c.pair(c.Model(),p,v,(.1,.1))
        with self.assertRaises(ValueError):c.Model(order=True)
        with self.assertRaises(ValueError):c.pair(c.Model(),p[:3],v,(.1,.1))

    def hairpin(self,n):
        x=np.linspace(0.,1.,n+1)
        return np.vstack((np.column_stack((x,x*0,x*0)),np.column_stack((x[::-1],x*0+.004,x*0))))

    def test_mesh_refinement_does_not_multiply_contact(self):
        energies=[]
        for n in (10,20,40):
            p=self.hairpin(n);r=c.cable(c.Model(order=2),p,np.zeros_like(p),1./n);energies.append(r['energy'])
            np.testing.assert_allclose(r['force'].sum(axis=0),0.,atol=1e-12)
            np.testing.assert_allclose(np.cross(p,r['force']).sum(axis=0),0.,atol=1e-12)
        expected=.5*100000.*.001**2
        self.assertLess(abs(energies[-1]-expected),.002)
        # This aligned parallel geometry is integrated exactly already; asking
        # roundoff (~4e-17 J) to decrease monotonically is not a refinement test.
        np.testing.assert_allclose(energies,expected,atol=1e-12,rtol=0.)

    def test_cable_contact_gradient(self):
        m=c.Model(damping=0.,order=4);p=self.hairpin(6);v=np.zeros_like(p)
        row=c.cable(m,p,v,1./6)
        for i in (2,3,9,10):
            a=p.copy();b=p.copy();a[i,1]+=1e-7;b[i,1]-=1e-7
            grad=(c.cable(m,a,v,1./6)['energy']-c.cable(m,b,v,1./6)['energy'])/2e-7
            self.assertAlmostEqual(grad,-row['force'][i,1],places=5)
