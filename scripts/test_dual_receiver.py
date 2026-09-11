import unittest
from dataclasses import replace
import numpy as np
from scripts import dual_receiver as c,test_two_drive_circuit as fixture


class DualReceiverTests(unittest.TestCase):
    def fixture(self,simultaneous=False):
        m=fixture.TwoDriveTests().model();s=c.State(c.h.State(c.h.drive.initial(m)));v=np.asarray(s.hybrid.drive.v).copy();receivers=[]
        for i in (0,1):
            index=m.mechanical.indices(i)[7:10];v[index[0]]=1.;x,_=c.hook(m,s,i);receivers.append(c.Receiver(center=tuple(map(float,x+(.00002 if simultaneous or i==0 else .00006)*np.array((1.,0.,0.)))),stiffness=1000.,damping=.1,capacity=100.))
        s=replace(s,hybrid=replace(s.hybrid,drive=replace(s.hybrid.drive,v=tuple(v))));return m,tuple(receivers),s

    def test_asynchronous_capture_shared_clock_and_energy(self):
        m,receivers,s=self.fixture();energy=c.accounted(m,receivers,s);end=c.step(m,receivers,s,.0001)
        self.assertTrue(all(a.crossed and not a.failed and a.anchor is not None for a in end.attachments));self.assertLess(end.attachments[0].events[0]['time'],end.attachments[1].events[0]['time']);self.assertAlmostEqual(end.hybrid.drive.time,.0001);self.assertLess(abs(c.accounted(m,receivers,end)-energy),1e-7)

    def test_simultaneous_capture_and_independent_miss_failure(self):
        m,receivers,s=self.fixture(True);end=c.step(m,receivers,s,.0001);self.assertLess(abs(end.attachments[0].events[0]['time']-end.attachments[1].events[0]['time']),1e-10)
        first=replace(receivers[0],center=tuple(np.array(receivers[0].center)+(0.,1.,0.)));second=replace(receivers[1],capacity=.01);receivers=(first,second);energy=c.accounted(m,receivers,s);end=c.step(m,receivers,s,.0001)
        self.assertIsNone(end.attachments[0].anchor);self.assertEqual(end.attachments[0].events[0]['kind'],'miss');self.assertTrue(end.attachments[1].failed);self.assertEqual([r['kind'] for r in end.attachments[1].events],['capture','receiver_failure']);self.assertLess(abs(c.accounted(m,receivers,end)-energy),1e-7)

    def test_event_and_state_interval_refinement(self):
        m,receivers,s=self.fixture();a=c.step(m,receivers,s,.0001);b=c.step(m,receivers,c.step(m,receivers,s,.00005),.00005)
        np.testing.assert_allclose(a.hybrid.drive.q,b.hybrid.drive.q,atol=1e-9,rtol=0.);np.testing.assert_allclose(a.hybrid.drive.v,b.hybrid.drive.v,atol=1e-7,rtol=0.)
        for x,y in zip(a.attachments,b.attachments):self.assertLess(abs(x.events[0]['time']-y.events[0]['time']),1e-9)


if __name__=='__main__':unittest.main()
