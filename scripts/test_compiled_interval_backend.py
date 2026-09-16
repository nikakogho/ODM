import unittest
from dataclasses import replace
import numpy as np
from scripts import compiled_interval_backend as c,motor_hold_reference as fixture


class CompiledIntervalTests(unittest.TestCase):
    def fixture(self):
        m,s,d,_=fixture.initial();return m,s,d

    def test_no_global_patch(self):
        self.assertIs(c.reference.h.drive.rigid.reel.evaluate,c.kernel.reference.evaluate)
        self.assertIsNot(c.evaluate,c.reference.h.drive.evaluate)
        self.assertIs(c.reference.advance.__globals__['h'],c.reference.h)
        self.assertIs(c.events.advance.__globals__['implicit'],c.reference)

    def test_full_drive_forces_and_ledgers(self):
        m,s,d=self.fixture();y=np.asarray(s.physical).copy();size=14+6*m.mechanical.cells
        for caps in ((1000.,0.),(0.,150.),(1000.,150.),(0.,0.)):
            a,ar=c.reference.h.drive.evaluate(m,y,d,caps,event_probe=True);b,br=c.evaluate(m,y,d,caps,event_probe=True)
            np.testing.assert_allclose(a,b,rtol=1e-10,atol=1e-7)
            for key in ar:
                if key=='scope':continue
                np.testing.assert_allclose(ar[key],br[key],rtol=1e-10,atol=1e-7,err_msg=key)

    def test_short_complete_interval_comparison(self):
        m,s,d=self.fixture();settings=dict(duty=d,clutch_capacity=1000.,brake_capacity=0.)
        a,_=c.reference.advance(m,s,.0002,**settings);b,_=c.advance(m,s,.0002,**settings)
        np.testing.assert_allclose(a.physical,b.physical,rtol=1e-9,atol=1e-7)
        self.assertEqual(a.modes,b.modes);self.assertEqual(a.time,b.time)
        self.assertLess(abs(c.reference.h.accounted(m,a)-c.reference.h.accounted(m,b)),1e-6)


if __name__=='__main__':unittest.main()
