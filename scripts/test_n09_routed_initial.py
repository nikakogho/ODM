import unittest
import numpy as np
from work.n09_route_development import supported_initial as initial


class Tests(unittest.TestCase):
    def test_real_straps_receiver_and_full_weight_have_no_vertical_brace(self):
        c,m,e,s,fixed,r=initial.fixture(16);mm=m.mechanical
        self.assertNotIn(1,fixed);self.assertNotIn(mm.size-7,fixed)
        self.assertFalse(any(7<=i<7+3*mm.cells for i in fixed))
        self.assertEqual(len(e.base.springs),len(c['straps'])+1)
        self.assertEqual([p.rest for p in e.base.springs[:-1]],[p['rest_m'] for p in c['straps']])
        self.assertLess(r['receiver_weight_residual_N'],.002)
        self.assertLess(r['equilibrium_force_residual_N'],.001)
        self.assertLess(r['initial_unlocked_acceleration_max'],.001)
        self.assertAlmostEqual(r['total_mass_kg'],166.24601240400546)
        np.testing.assert_array_equal(np.asarray(s.drive.v),0.)


if __name__=='__main__':unittest.main()
