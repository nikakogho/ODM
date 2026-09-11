import unittest
import numpy as np
from scripts import wound_inventory_kinematics as k


class InventoryTests(unittest.TestCase):
    def test_seeded_arbitrary_kinematics_first_moment_balance(self):
        rng=np.random.default_rng(7281);m=k.winding.Helix()
        for _ in range(100):
            row=k.audit(m,rng.uniform(.001,m.capacity),rng.uniform(-5,5),rng.uniform(-10,10),rng.uniform(-1,1),*rng.normal(size=(3,3)),offset=tuple(rng.normal(size=3)))
            self.assertLess(np.linalg.norm(row['kinematic_residual']),1e-12)

    def test_partial_turn_spin_momentum_not_equal_uniform_ring(self):
        m=k.winding.Helix();row=k.audit(m,m.arc_per_radian*np.pi/2,0.,10.,.1,(0,0,0),(0,0,0),(0,0,0))
        self.assertGreater(np.linalg.norm(row['averaged_momentum_error']),1e-5)

    def test_full_turn_zero_transverse_momentum_difference(self):
        m=k.winding.Helix();row=k.audit(m,m.arc_per_radian*2*np.pi,0.,10.,.1,(0,0,0),(0,0,0),(0,0,0))
        self.assertLess(np.linalg.norm(row['averaged_momentum_error']),1e-15)

    def test_independent_differentiated_exact_mass_moments(self):
        m=k.winding.Helix();length=.5;angle=.8;spin=3.;feed=.2;x=np.array([.1,-.3,.4]);v=np.array([.2,.5,-.1]);offset=np.array([.1,.2,.3]);row=k.audit(m,length,angle,spin,feed,x,v,(0,0,0),offset)
        def first(t):
            mass,f,_=k.winding.moments(m,length-feed*t);a=angle+spin*t;r=np.array(((np.cos(a),-np.sin(a),0),(np.sin(a),np.cos(a),0),(0,0,1)))
            return mass*(x+v*t+offset)+r@f
        delta=1e-6;numeric=(first(delta)-first(-delta))/(2*delta)
        np.testing.assert_allclose(numeric,row['first_moment_rate'],atol=1e-10,rtol=1e-8)

    def test_capacity_and_nonfinite_rejected(self):
        m=k.winding.Helix()
        with self.assertRaises(ValueError):k.audit(m,m.capacity+1.,0.,0.,0.,(0,0,0),(0,0,0),(0,0,0))


if __name__=='__main__':unittest.main()
