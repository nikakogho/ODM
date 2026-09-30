import unittest
import numpy as np
from work import n09_swivel_mode_participation as a


class Tests(unittest.TestCase):
    def test_independent_diagonal_oscillators(self):
        M=np.diag([2.,3.]);omega=np.array([2*np.pi*10,2*np.pi*1000]);K=np.diag(np.diag(M)*omega**2)
        r=a.partition(K,M,np.array([1.,2.]),np.eye(2),cutoffs=(100.,))
        self.assertTrue(r['passed']);self.assertAlmostEqual(r['initial_energy_J'],7.)
        row=r['bands'][0];self.assertEqual(row['mode_count'],1);self.assertAlmostEqual(row['energy_J'],6.)
        np.testing.assert_allclose(row['displacement_sum_bound'],[0.,2/omega[1]],atol=1e-14)
        np.testing.assert_allclose(row['rate_sum_bound'],[0.,2.],atol=1e-14)
    def test_coordinate_rotation_preserves_energy_and_output_bounds(self):
        angle=.3;R=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
        M=np.diag([2.,3.]);K=np.diag([200.,3000000.]);v=np.array([1.,2.])
        base=a.partition(K,M,v,np.eye(2),cutoffs=(100.,))
        rotated=a.partition(R.T@K@R,R.T@M@R,R.T@v,R,cutoffs=(100.,))
        self.assertTrue(rotated['passed']);self.assertAlmostEqual(base['initial_energy_J'],rotated['initial_energy_J'])
        np.testing.assert_allclose(base['bands'][0]['rate_sum_bound'],rotated['bands'][0]['rate_sum_bound'],atol=1e-10)
    def test_unstable_asymmetric_or_zero_impulse_rejected(self):
        for K,v in ((np.diag([-1.,2.]),np.ones(2)),(np.array([[1.,2.],[0.,3.]]),np.ones(2)),(np.eye(2),np.zeros(2))):
            with self.assertRaises(ValueError):a.partition(K,np.eye(2),v,np.eye(2))


if __name__=='__main__':unittest.main()
