import unittest
from dataclasses import replace
import numpy as np
from experiments import test_variational_capture as fixture,variational_capture as reference
from scripts import implicit_capture_candidate as candidate


class ImplicitCaptureTests(unittest.TestCase):
    def test_capture_miss_and_failure_with_energy(self):
        for case in ('capture','miss','failure'):
            m,base,r,s=fixture.CaptureTests().fixture();m=replace(m,numerical_backend='compiled')
            if case=='miss':r=replace(r,center=(1.00005,.4,.1))
            if case=='failure':r=replace(r,capacity=1.)
            initial=reference.accounted(m,base,r,s);a=candidate.step(m,base,r,s,.0001);b=reference.step(m,base,r,s,.0001)
            self.assertEqual([x['kind'] for x in a.events],[x['kind'] for x in b.events]);self.assertLess(abs(reference.accounted(m,base,r,a)-initial),1e-7)
            np.testing.assert_allclose(a.hybrid.drive.q,b.hybrid.drive.q,atol=1e-7,rtol=0.);np.testing.assert_allclose(a.hybrid.drive.v,b.hybrid.drive.v,atol=1e-5,rtol=0.)

    def test_receiver_event_time_and_motion_refine(self):
        m,base,r,s=fixture.CaptureTests().fixture();m=replace(m,numerical_backend='compiled');a=candidate.step(m,base,r,s,.0001);b=candidate.step(m,base,r,candidate.step(m,base,r,s,.00005),.00005)
        for key in ('q','v'):np.testing.assert_allclose(getattr(a.hybrid.drive,key),getattr(b.hybrid.drive,key),atol=1e-7,rtol=0.)
        self.assertLess(abs(a.events[0]['time']-b.events[0]['time']),1e-9)


if __name__=='__main__':unittest.main()
