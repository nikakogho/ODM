import unittest
import numpy as np
from scripts import material_boundary_port as p,spatial_material_flux as f


class BoundaryPortTests(unittest.TestCase):
    def test_matches_equal_state_ale_flux_for_payout_and_retrieval(self):
        rng=np.random.default_rng(1909);m=f.Material()
        for _ in range(100):
            g=rng.normal(size=3);g*=rng.uniform(.5,1.5)/np.linalg.norm(g);v=rng.normal(size=3);w=rng.uniform(-3,3);x=rng.normal(size=3)
            row=p.left_port(m,g,v,w,x);flux,_=f.face(m,(g,v),(g,v),w)
            np.testing.assert_allclose(row['momentum_rate'],flux[3:6],atol=1e-13)
            self.assertAlmostEqual(row['energy_rate'],flux[6],places=12)
            np.testing.assert_allclose(row['outlet_velocity'],-flux[:3],atol=1e-13)

    def test_galilean_mass_momentum_and_energy_covariance(self):
        m=f.Material();g=[1.1,.1,0];v=np.array([.2,-.4,.1]);boost=np.array([3.,-2.,1.]);x=[1,2,3]
        for w in (-2.,0.,2.):
            a=p.left_port(m,g,v,w,x);b=p.left_port(m,g,v+boost,w,x)
            np.testing.assert_allclose(b['momentum_rate'],a['momentum_rate']+a['mass_rate']*boost,atol=1e-12)
            self.assertAlmostEqual(b['energy_rate'],a['energy_rate']+boost@a['momentum_rate']+.5*(boost@boost)*a['mass_rate'],places=11)

    def test_stretched_stationary_outlet_needs_transport_energy(self):
        m=f.Material(100.,.2);g=np.array([1.1,0,0]);w=-2.;v=-w*g
        row=p.left_port(m,g,v,w,[0,0,0]);self.assertEqual(row['boundary_work'],0.)
        self.assertGreater(abs(row['transport_energy_rate']),1.)
        self.assertAlmostEqual(row['energy_rate'],row['transport_energy_rate'])

    def test_angular_momentum_origin_shift(self):
        m=f.Material();x=np.array([1.,2.,3.]);shift=np.array([.2,.5,-1.])
        a=p.left_port(m,[1.2,0,0],[.5,.2,.1],-1.,x);b=p.left_port(m,[1.2,0,0],[.5,.2,.1],-1.,x-shift)
        np.testing.assert_allclose(b['angular_momentum_rate'],a['angular_momentum_rate']-np.cross(shift,a['momentum_rate']),atol=1e-12)

    def test_invalid_inputs_rejected(self):
        for g,v,w,x in (([0,0,0],[0,0,0],0,[0,0,0]),([1,0,0],[0,0],0,[0,0,0]),([1,0,0],[0,0,0],float('nan'),[0,0,0])):
            with self.assertRaises(ValueError):p.left_port(f.Material(),g,v,w,x)


if __name__=='__main__':unittest.main()
