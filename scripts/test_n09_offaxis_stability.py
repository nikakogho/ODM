import unittest
import numpy as np
from work.n09_offaxis_stability import modes


class LocalModes(unittest.TestCase):
    def test_mass_weighted_frequencies(self):
        values,_,error=modes(np.diag([8.,27.]),np.diag([2.,3.]))
        np.testing.assert_allclose(values,[4.,9.]);self.assertEqual(error,0.)

    def test_instability_is_not_clipped(self):
        values,_,_=modes(np.diag([-1.,2.]),np.eye(2));self.assertLess(values[0],0.)

    def test_asymmetry_rejected(self):
        with self.assertRaises(ValueError):modes(np.array([[1.,3.],[0.,1.]]),np.eye(2))


if __name__=='__main__':unittest.main()
