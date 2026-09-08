import unittest
import math
import numpy as np
from simulation.src.odm_sim import r13_wound_geometry as m


class WoundGeometryTests(unittest.TestCase):
    def test_material_arc_length_and_actual_turn_clearance(self):
        model=m.Helix()
        for label in np.linspace(0,model.capacity,30):
            p,t=m.point(model,float(label)); self.assertAlmostEqual(float(t@t),1.,places=14)
            eps=1e-6; numeric=(m.point(model,float(label+eps))[0]-m.point(model,float(label-eps))[0])/(2*eps)
            np.testing.assert_allclose(numeric,t,atol=1e-9,rtol=1e-8)
        self.assertGreater(model.adjacent_turn_clearance,model.diameter)
        with self.assertRaisesRegex(m.EnergyError,'intersect'): m.Helix(pitch=.005)

    def test_exact_partial_turn_moments_match_independent_quadrature(self):
        model=m.Helix(); nodes,weights=np.polynomial.legendre.leggauss(256)
        for length in (0.,1e-9,.001,.07,1.23,model.capacity):
            mass,first,second=m.moments(model,length); p=np.array([m.point(model,float(length*(x+1)/2))[0] for x in nodes])
            w=weights*length*model.density/2
            self.assertEqual(mass,model.density*length)
            np.testing.assert_allclose(first,w@p,atol=2e-16,rtol=1e-10)
            np.testing.assert_allclose(second,np.einsum('i,ij,ik->jk',w,p,p),atol=2e-17,rtol=1e-9)

    def test_inventory_derivative_is_actual_exit_mass_flux(self):
        model=m.Helix()
        for length in (.01,.1,1.,3.):
            eps=1e-6; plus=m.moments(model,length+eps); minus=m.moments(model,length-eps); p,_=m.point(model,length)
            self.assertAlmostEqual((plus[0]-minus[0])/(2*eps),model.density,delta=1e-11)
            np.testing.assert_allclose((plus[1]-minus[1])/(2*eps),model.density*p,atol=1e-12,rtol=1e-7)
            np.testing.assert_allclose((plus[2]-minus[2])/(2*eps),model.density*np.outer(p,p),atol=1e-13,rtol=1e-7)

    def test_kinetic_matrix_matches_material_velocity_integral(self):
        model=m.Helix(); rng=np.random.default_rng(1315); nodes,weights=np.polynomial.legendre.leggauss(256)
        for _ in range(10):
            length=float(rng.uniform(.01,model.capacity)); angle=float(rng.uniform(-4,4)); offset=rng.normal(size=3)*.1
            matrix=m.kinetic_matrix(model,length,angle,tuple(map(float,offset))); v=rng.normal(size=7)
            c=math.cos(angle); s=math.sin(angle); rotation=np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
            energy=0.
            for x,w in zip(nodes,weights):
                p=rotation@m.point(model,float(length*(x+1)/2))[0]
                velocity=v[:3]+np.cross(v[3:6],offset+p)+v[6]*np.cross((0.,0.,1.),p)
                energy+=model.density*length*w/4*(velocity@velocity)
            self.assertAlmostEqual(float(.5*v@matrix@v),float(energy),delta=1e-13)
            self.assertGreater(np.linalg.eigvalsh(matrix)[0],-1e-14)

    def test_finite_capacity_and_zero_inventory(self):
        model=m.Helix(); np.testing.assert_array_equal(m.kinetic_matrix(model,0.),np.zeros((7,7)))
        self.assertGreater(model.capacity,3.); self.assertLess(model.capacity,4.)
        with self.assertRaisesRegex(m.EnergyError,'overfilled'): m.moments(model,model.capacity+.01)
        with self.assertRaises(m.EnergyError): m.moments(model,-1.)


if __name__=='__main__': unittest.main()
