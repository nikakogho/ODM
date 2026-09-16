import unittest
import numpy as np
from scripts import ale_port_event_interval as e
from scripts.test_carrier_current_join import fixture


class EventIntervalTests(unittest.TestCase):
    def test_brake_arrest_refines_without_crossing(self):
        m=fixture();y=e.phase.current.initial(m,speed=.01,gradient=(1.,0.,0.));caps=(0.,1.)
        modes=e.phase.current.evaluate(m,y,caps=caps)[1]['modes'];self.assertEqual(modes,(2,1))
        a,ra=e.advance(m,y,.005,modes=modes,caps=caps,maximum_step=1e-5)
        b,rb=e.advance(m,y,.005,modes=modes,caps=caps,maximum_step=5e-6,method='RK45')
        self.assertEqual(ra['events'][0]['kind'],'zero_slip');self.assertLess(ra['elapsed'],.005)
        self.assertLess(abs(ra['slip'][1]),1e-10);self.assertLess(abs(ra['elapsed']-rb['elapsed']),1e-9)
        np.testing.assert_allclose(a,b,atol=1e-7,rtol=1e-7);self.assertLess(abs(ra['energy_error']),2e-7)

    def test_smooth_lock_has_no_invented_event(self):
        m=fixture();y=e.phase.current.initial(m,speed=0.);caps=(100.,100.)
        end,row=e.advance(m,y,.0002,modes=(0,0),caps=caps,duty=.05)
        self.assertEqual(row['events'],[]);self.assertEqual(row['elapsed'],.0002)
        self.assertEqual(end[6],y[6]);self.assertEqual(end[15],0.)

    def test_capacity_crossing_is_localized(self):
        m=fixture();y=e.phase.current.initial(m,speed=0.);caps=(100.,.12)
        end,row=e.advance(m,y,.005,modes=(0,0),caps=caps,duty=.05,maximum_step=2e-5)
        self.assertEqual(row['events'][0]['kind'],'capacity');self.assertEqual(row['events'][0]['port'],1)
        self.assertLess(abs(abs(row['port_forces'][1])-.12),1e-9)
        self.assertEqual(end[6],y[6]);self.assertEqual(end[15],0.)


if __name__=='__main__':unittest.main()
