import unittest
import numpy as np
from simulation.scripts.r1304_linear_chain_reference import system,propagator
from simulation.scripts.probe_r1304_elastic_reference import campaign


class ElasticReferenceTests(unittest.TestCase):
    def test_independent_propagator_energy_and_semigroup(self):
        rest=np.array([1.,.8,1.2]); mass=np.array([1.,2.,3.]); A,K=system(rest,mass,1000.)
        np.testing.assert_allclose(propagator(rest,mass,1000.,.2),propagator(rest,mass,1000.,.1)@propagator(rest,mass,1000.,.1),atol=1e-12)
        W=np.block([[K,np.zeros((3,3))],[np.zeros((3,3)),np.diag(mass)]])
        np.testing.assert_allclose(A.T@W+W@A,0.,atol=1e-12)
        for invalid in ([0.,1.,1.],[float('nan'),1.,1.]):
            with self.assertRaises(ValueError): system(invalid,mass,1000.)

    def test_actual_cable_converges_to_independent_deformation(self):
        rows=campaign()
        for a,b in zip(rows,rows[1:]):
            for key in ('position_error_m','velocity_error_m_s','numerical_loss_J'): self.assertLess(b[key],.6*a[key])
        self.assertLess(rows[-1]['position_error_m'],5e-5)
        self.assertLess(rows[-1]['velocity_error_m_s'],.003)
        self.assertLess(max(rows[-1]['relative_position_error'],rows[-1]['relative_velocity_error']),.01)
        self.assertTrue(all(abs(r['energy_defect_J'])<1e-10 for r in rows))
