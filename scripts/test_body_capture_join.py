import unittest
from dataclasses import replace
import numpy as np
from scripts import body_capture_join as c,body_drive_join as d,test_body_drive_join as fixture


class CaptureBodyTests(unittest.TestCase):
    def case(self,offset=0.,capacity=1000.):
        m=fixture.DriveBodyTests().model();s=d.initial(m,stretch=1.001);v=list(s.v);v[7]=1.;s=replace(s,v=tuple(v));target=c.Receiver(center=(s.q[7]+5e-6,s.q[8]+offset,s.q[9]),stiffness=100.,damping=1e-6,capacity=capacity)
        return m,target,c.State(c.h.State(s))

    def test_capture_refines_without_state_or_energy_reset(self):
        m,target,start=self.case();energy=c.accounted(m,target,start);ends=[]
        for dt,count in ((1e-5,2),(5e-6,4)):
            state=start
            for _ in range(count):state=c.step(m,target,state,dt)
            self.assertTrue(state.crossed);self.assertIsNotNone(state.anchor);self.assertFalse(state.failed);self.assertEqual(len(state.events),1)
            self.assertEqual(state.events[0]['kind'],'capture');self.assertAlmostEqual(state.events[0]['time'],5e-6,delta=1e-8)
            self.assertLess(abs(c.accounted(m,target,state)-energy),1e-7);ends.append(state)
        np.testing.assert_allclose(ends[0].hybrid.drive.q,ends[1].hybrid.drive.q,atol=1e-8,rtol=0.)
        np.testing.assert_allclose(ends[0].hybrid.drive.v,ends[1].hybrid.drive.v,atol=1e-7,rtol=0.)

    def test_miss_has_no_receiver_spring(self):
        m,target,start=self.case(offset=.1);end=c.step(m,target,start,1e-5)
        self.assertTrue(end.crossed);self.assertIsNone(end.anchor);self.assertEqual(end.events[0]['kind'],'miss');self.assertIs(c.active_model(m,target,end),m)

    def test_overload_releases_energy_once(self):
        m,target,start=self.case(capacity=1e-4);energy=c.accounted(m,target,start);end=c.step(m,target,start,1e-5)
        self.assertTrue(end.failed);self.assertEqual([row['kind'] for row in end.events],['capture','receiver_failure']);self.assertGreater(end.fracture_heat,0.)
        again=c.step(m,target,end,1e-5);self.assertEqual(again.fracture_heat,end.fracture_heat);self.assertEqual(again.events,end.events);self.assertLess(abs(c.accounted(m,target,again)-energy),1e-7)

    def test_existing_environment_is_preserved(self):
        from scripts import test_body_environment_join as environmental
        m=environmental.EnvironmentJoinTests().model();_,target,s=self.case();s=replace(s,crossed=True,anchor=tuple(c.hook(m,s)[0]));active=c.active_model(m,target,s)
        self.assertEqual(active.mechanical.cable_environment.springs[:-1],m.mechanical.cable_environment.springs)
        self.assertEqual(active.mechanical.straps,m.mechanical.straps)


if __name__=='__main__':unittest.main()
