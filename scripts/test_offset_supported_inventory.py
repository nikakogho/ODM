import unittest
import numpy as np
from scripts import offset_supported_inventory as offset


class OffsetInventoryTests(unittest.TestCase):
    def test_centered_recovers_reference_and_offset_preserves_initial_free_span(self):
        m,y,duty,_=offset.base.initial(8)
        centered,z,d,_=offset.initial(8,(0.,0.,0.))
        self.assertEqual(m,centered);np.testing.assert_array_equal(y,z);self.assertEqual(duty,d)
        off,w,_,info=offset.initial(8)
        np.testing.assert_array_equal(y[24:],w[24:])
        np.testing.assert_allclose(info['closure'],0.,atol=1e-12)
        self.assertGreater(np.linalg.norm(np.array(info['initial_acceleration'])[3:6]),1.)
        self.assertNotEqual(off.mechanical.fixed_hook,m.mechanical.fixed_hook)

    def test_invalid_offsets(self):
        for value in ([0.,0.,0.],(0.,0.),(True,0.,0.),(float('nan'),0.,0.),(.6,0.,0.)):
            with self.assertRaises(ValueError):offset.initial(8,value)


if __name__=='__main__':unittest.main()
