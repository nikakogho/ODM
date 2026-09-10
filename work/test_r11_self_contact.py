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

    def test_compiled_contact_matches_reference_seeded_geometries(self):
        rng=np.random.default_rng(83)
        for _ in range(30):
            p=self.hairpin(6)+rng.normal(0.,.0001,(14,3));v=rng.normal(0.,.1,p.shape)
            m=c.Model(order=4);a=c.cable(m,p,v,1./6);b=c.cable(m,p,v,1./6,compiled=True)
            np.testing.assert_allclose(a['force'],b['force'],atol=1e-11,rtol=1e-11)
            self.assertAlmostEqual(a['energy'],b['energy'],places=12);self.assertAlmostEqual(a['loss'],b['loss'],places=11)

    def test_narrow_crossing_contact_is_not_missed_by_gauss_nodes(self):
        # The crossing is near x=.01 on a metre-long segment, far from ordinary
        # low-order whole-segment Gauss nodes. The capsule support must be split.
        p=np.array(((0.,0.,0.),(1.,0.,0.),(.01,-.5,.004),(.01,.5,.004)))
        v=np.zeros_like(p);energies=[]
        for order in (2,4,8,16):
            r=c.cable(c.Model(order=order,damping=0.),p,v,1.,compiled=True)
            self.assertGreater(r['energy'],0.);energies.append(r['energy'])
            np.testing.assert_allclose(r['force'].sum(axis=0),0.,atol=1e-12)
        self.assertLess(abs(energies[-1]-energies[-2]),1e-7)

    def test_compiled_separation_bound_matches_independent_geometry(self):
        from simulation.src.odm_sim.r11_spatial_cable import segment_distance
        rng=np.random.default_rng(921)
        for _ in range(30):
            p=rng.normal(0.,.01,(6,3));expected=min(.005,min(segment_distance(p[i],p[i+1],p[j],p[j+1]) for i in range(5) for j in range(i+2,5)))
            self.assertAlmostEqual(c.minimum_distance_raw(p,.1,.005),expected,places=12)
