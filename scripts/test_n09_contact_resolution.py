import unittest
import numpy as np
from scripts.n09_contact_resolution import case


class Tests(unittest.TestCase):
    def test_mesh_refines_toward_independent_circle_integrals(self):
        rows=[case(n) for n in (8,16,32,64)]
        for old,new in zip(rows,rows[1:]):
            self.assertLess(new['force_error_N'],.26*old['force_error_N'])
            self.assertLess(new['energy_relative_error'],old['energy_relative_error'])
            self.assertLess(new['heat_relative_error'],old['heat_relative_error'])
        self.assertFalse(rows[1]['force_pass']);self.assertTrue(rows[-1]['force_pass'])

    def test_more_quadrature_does_not_hide_polygon_error(self):
        low,high=case(8,4),case(8,16)
        np.testing.assert_allclose(low['reaction_N'],high['reaction_N'],atol=1e-8)
        self.assertGreater(high['force_error_N'],30.)


if __name__=='__main__':unittest.main()
