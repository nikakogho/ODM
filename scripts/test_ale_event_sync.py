import unittest
import numpy as np
from scripts import ale_event_sync as s
from scripts.test_carrier_current_join import fixture
from scripts import carrier_current_join as c


class SynchronizationTests(unittest.TestCase):
    def test_tiny_error_projection_preserves_internal_momentum(self):
        m=fixture();y=c.initial(m,speed=1e-11);y[17]=2e-10;y[9:15]=[.1,.2,.3,.01,.02,.03];original=y.copy()
        for indices in ((0,),(1,),(0,1)):
            result,r=s.synchronize(m.mechanical.carrier,y,indices)
            self.assertLess(r['maximum_final_slip'],1e-12);self.assertLess(abs(r['projection_work']),1e-10)
            self.assertLess(r['linear_impulse'],1e-12);self.assertLess(r['angular_impulse'],1e-12)
            np.testing.assert_array_equal(result[:9],y[:9]);np.testing.assert_array_equal(result[18:],y[18:]);np.testing.assert_array_equal(y,original)

    def test_refuses_real_slip(self):
        m=fixture();y=c.initial(m,speed=.01)
        with self.assertRaises(ValueError):s.synchronize(m.mechanical.carrier,y,(1,))


if __name__=='__main__':unittest.main()
