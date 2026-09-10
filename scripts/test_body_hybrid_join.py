import unittest
from dataclasses import replace
import numpy as np
from scripts import body_hybrid_join as h,body_drive_join as d,test_body_drive_join as fixture


class BodyHybridTests(unittest.TestCase):
    def model(self):return fixture.DriveBodyTests().model()

    def test_dynamic_stop_heat_and_momenta(self):
        m=self.model();s=d.initial(m);v=list(s.v);v[m.mechanical.mechanical.size-1]=-.1;s=h.State(replace(s,v=tuple(v)));energy=h.accounted(m,s);p0=h.body.evaluate(m.mechanical,s.drive.q,s.drive.v)
        for _ in range(20):s=h.step(m,s,1e-5,clutch_capacity=1.)
        self.assertEqual(s.modes,(0,2));self.assertGreater(s.drive.clutch_heat,0.);self.assertTrue(any(e['reason']=='zero_slip' for e in s.events));self.assertLess(abs(h.accounted(m,s)-energy),1e-6)
        after=h.body.evaluate(m.mechanical,s.drive.q,s.drive.v)
        for name in ('momentum','angular_momentum'):np.testing.assert_allclose(after[name],p0[name],atol=1e-8)

    def test_capacity_drop_releases_and_dissipates(self):
        m=self.model();s=h.State(d.initial(m,stretch=1.01));held=h.step(m,s,1e-5,10.,10.);self.assertEqual(held.modes,(0,0))
        end=h.step(m,held,1e-5,10.,.001);self.assertNotEqual(end.modes[1],0);self.assertGreater(end.drive.brake_heat,0.)

    def test_zero_slip_refinement(self):
        m=self.model();s=d.initial(m);v=list(s.v);v[m.mechanical.mechanical.size-1]=-.1;initial=h.State(replace(s,v=tuple(v)));ends=[]
        for count,dt in ((20,1e-5),(40,5e-6)):
            s=initial
            for _ in range(count):s=h.step(m,s,dt,1.,0.)
            ends.append(s)
        np.testing.assert_allclose(ends[0].drive.q,ends[1].drive.q,atol=1e-8,rtol=0.);np.testing.assert_allclose(ends[0].drive.v,ends[1].drive.v,atol=1e-6,rtol=0.)
        self.assertLess(abs(ends[0].events[0]['time']-ends[1].events[0]['time']),1e-7)

    def test_capacity_event_occurs_inside_interval_without_forced_lock(self):
        m=self.model();base=d.initial(m);n=m.mechanical.mechanical.size;q=list(base.q);v=list(base.v)
        q[n-2]=m.electrical.gear.ratio*.8/m.electrical.gear.mesh_stiffness;v[n-2]=16.;s=h.State(replace(base,q=tuple(q),v=tuple(v)));energy=h.accounted(m,s)
        for _ in range(20):s=h.step(m,s,.0001,1.,10.)
        events=[e for e in s.events if e['reason']=='capacity'];self.assertTrue(events);self.assertGreater(s.drive.clutch_heat,0.)
        self.assertLess(max(e['bracket_end']-e['bracket_start'] for e in events),1e-9);self.assertLess(abs(h.accounted(m,s)-energy),1e-6)


if __name__=='__main__':unittest.main()
