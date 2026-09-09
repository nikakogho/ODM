"""Capacity-boundary stress against the exact scalar endpoint-friction law."""
import unittest
import numpy as np
from simulation.scripts.r13_monolithic_coulomb import step
from simulation.scripts.r13_radau_rotor import Model


class CapacityBoundaryStressTests(unittest.TestCase):
    def test_signs_steps_and_loads_on_both_sides_of_capacity(self):
        x=np.array([[.9,-.01,0.],[.9,.01,0.]])
        model=Model(np.array([.02]),np.ones(2),radius=1.,ea=100.,stiffness=5000.,mu=.2,pinned=(0,1))
        capacity=1.8; tested=0
        for dt in (1e-6,.001,.1):
            for omega in (-1.,0.,1.):
                for sign in (-1.,1.):
                    for offset in (-1e-10,-np.finfo(float).eps,0.,np.finfo(float).eps,1e-10):
                        torque=sign*capacity*(1+offset)
                        free=omega+dt*torque/model.inertia
                        expected=np.sign(free)*max(abs(free)-dt*capacity/model.inertia,0.)
                        result=step(model,x,np.zeros_like(x),0.,omega,dt,torque=torque,tolerance=1e-10,solver='banded')
                        self.assertAlmostEqual(result.omega,expected,delta=2e-8)
                        self.assertLessEqual(result.residual_m_s,1e-10)
                        self.assertGreaterEqual(result.friction_heat_J,-1e-12)
                        self.assertLess(abs(result.energy_defect_J),1e-10)
                        np.testing.assert_array_equal(result.positions,x)
                        tested+=1
        self.assertEqual(tested,90)
