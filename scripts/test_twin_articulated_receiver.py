import unittest
from dataclasses import replace
import numpy as np
from scripts import twin_articulated_receiver as c,test_twin_articulated_drive as fixture


class ReceiverTests(unittest.TestCase):
    def fixture(self,simultaneous=False):
        m=fixture.ArticulatedDriveTests().model();s=c.State(c.h.State(c.h.drive.initial(m)));v=np.asarray(s.hybrid.drive.v).copy();receivers=[]
        for i in (0,1):
            index=m.mechanical.cable.indices(i)[7:10];v[index[0]]=1.;x,_=c.hook(m,s,i)
            receivers.append(c.Receiver(center=tuple(map(float,x+(.00002 if simultaneous or i==0 else .00006)*np.array((1.,0.,0.)))),stiffness=1000.,damping=.1,capacity=100.))
        return m,tuple(receivers),replace(s,hybrid=replace(s.hybrid,drive=replace(s.hybrid.drive,v=tuple(v))))

    def test_shared_capture_energy_and_refinement(self):
        m,receivers,s=self.fixture();energy=c.accounted(m,receivers,s)
        a=c.step(m,receivers,s,.0001);b=c.step(m,receivers,c.step(m,receivers,s,.00005),.00005)
        self.assertTrue(all(x.anchor is not None and not x.failed for x in a.attachments))
        self.assertLess(a.attachments[0].events[0]['time'],a.attachments[1].events[0]['time'])
        for end in (a,b):self.assertLess(abs(c.accounted(m,receivers,end)-energy),1e-7);c.validate(m,end)
        np.testing.assert_allclose(a.hybrid.drive.q,b.hybrid.drive.q,atol=1e-9,rtol=0.)
        np.testing.assert_allclose(a.hybrid.drive.v,b.hybrid.drive.v,atol=1e-7,rtol=0.)
        for x,y in zip(a.attachments,b.attachments):self.assertLess(abs(x.events[0]['time']-y.events[0]['time']),1e-9)

    def test_simultaneous_and_miss_weak_receiver(self):
        m,receivers,s=self.fixture(True);end=c.step(m,receivers,s,.0001)
        self.assertLess(abs(end.attachments[0].events[0]['time']-end.attachments[1].events[0]['time']),1e-10)
        receivers=(replace(receivers[0],center=tuple(np.array(receivers[0].center)+(0.,1.,0.))),replace(receivers[1],capacity=.01))
        energy=c.accounted(m,receivers,s);end=c.step(m,receivers,s,.0001)
        self.assertIsNone(end.attachments[0].anchor);self.assertEqual(end.attachments[0].events[0]['kind'],'miss')
        self.assertTrue(end.attachments[1].failed);self.assertLess(abs(c.accounted(m,receivers,end)-energy),1e-7);c.validate(m,end)


if __name__=='__main__':unittest.main()
