import unittest
import numpy as np
from simulation.src.odm_sim import r13_storage_chain as m
from simulation.tests.test_r13_storage_chain import fixture


class ContractedInertiaTests(unittest.TestCase):
    def test_scalar_kinetic_equals_full_matrix_with_complex_derivatives(self):
        rng=np.random.default_rng(131920); model,start=fixture()
        for cells in (1,2,4):
            refined,s=m.refine_spans(model,start,cells); q=np.array(s.q); v=rng.normal(size=len(q))*.01
            for index in (3,9,12,15,len(q)-1):
                z=q.astype(complex); z[index]+=1j*1e-25; matrix,potential=m.integrals(refined,z); kinetic,other=m.integrals(refined,z,velocity=v)
                self.assertAlmostEqual(float(kinetic.real),float((.5*v@matrix@v).real),places=13)
                self.assertAlmostEqual(float(kinetic.imag/1e-25),float((.5*v@matrix@v).imag/1e-25),places=11)
                self.assertEqual(potential,other)

    def test_acceleration_pressure_and_power_recover_full_tensor_reference(self):
        rng=np.random.default_rng(131921); model,start=fixture()
        for cells in (1,2,4):
            refined,s=m.refine_spans(model,start,cells); s=m.consistent_state(refined,s.q,rng.normal(size=len(s.q))*.01)
            a=m.evaluate(refined,s,derivatives='full'); b=m.evaluate(refined,s)
            np.testing.assert_allclose(a['acceleration'],b['acceleration'],rtol=1e-9,atol=1e-9)
            self.assertAlmostEqual(a['minimum_normal_per_length'],b['minimum_normal_per_length'],places=9)
            self.assertLess(abs(b['energy_rate']-b['constraint_power']),1e-9)


if __name__=='__main__': unittest.main()
