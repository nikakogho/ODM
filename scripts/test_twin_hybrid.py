import unittest
from dataclasses import replace
import numpy as np
from scripts import twin_hybrid as h,two_drive_circuit as d,twin_winding as t,test_two_drive_circuit as fixture


class TwinHybridTests(unittest.TestCase):
    def test_free_and_static_limit_match_existing_shared_drive(self):
        m=fixture.TwoDriveTests().model()
        for modes,clutch,brake in ((('free','free'),(0.,0.),(0.,0.)),(('clutch','brake'),(10.,0.),(0.,10.))):
            start=d.initial(m,modes=modes);a=d.step(m,start,1e-5,(-10.,20.),clutch_capacities=clutch,brake_capacities=brake);b=h.step(m,h.State(start),1e-5,requests=(-10.,20.),clutch_capacities=clutch,brake_capacities=brake)
            for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(a,key),getattr(b.drive,key),atol=1e-11,rtol=0.)

    def test_asymmetric_slip_has_four_ledgers_and_conserves_momenta(self):
        m=fixture.TwoDriveTests().model();start=d.initial(m);v=np.array(start.v)
        for i in (0,1):v[m.mechanical.indices(i)[-1]]=1. if i==0 else -2.
        s=h.State(replace(start,v=tuple(v)));energy=h.accounted(m,s);before=t.evaluate(m.mechanical,np.array(s.drive.q),v)
        for _ in range(10):s=h.step(m,s,1e-5,clutch_capacities=(.1,.2))
        self.assertGreater(s.drive.friction_heat[0],0.);self.assertGreater(s.drive.friction_heat[2],0.);self.assertEqual(s.drive.friction_heat[1]+s.drive.friction_heat[3],0.)
        self.assertLess(abs(h.accounted(m,s)-energy),1e-7);after=t.evaluate(m.mechanical,np.array(s.drive.q),np.array(s.drive.v))
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)

    def test_capacity_drop_releases_selected_static_port(self):
        m=fixture.TwoDriveTests().model();s=h.step(m,h.State(d.initial(m)),1e-5,clutch_capacities=(10.,10.),brake_capacities=(10.,10.),requests=(-10.,20.))
        after=h.step(m,s,1e-5,clutch_capacities=(0.,10.),brake_capacities=(0.,10.),requests=(-10.,20.))
        self.assertEqual(after.modes[:2],(2,2));self.assertTrue(after.events);self.assertEqual(after.drive.modes[0],'free')

    def test_interval_refinement_and_invalid_heat_callback(self):
        m=fixture.TwoDriveTests().model();start=d.initial(m);v=np.array(start.v);v[m.mechanical.indices(0)[-1]]=.01;start=h.State(replace(start,v=tuple(v)));ends=[]
        for dt,count in ((1e-5,10),(5e-6,20)):
            s=start
            for _ in range(count):s=h.step(m,s,dt,clutch_capacities=(.1,.2))
            ends.append(s)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(ends[0].drive,key),getattr(ends[1].drive,key),atol=1e-8,rtol=0.)
        with self.assertRaises(ValueError):d.step(m,d.initial(m),1e-5,friction=lambda q,v:(np.zeros(len(q)),np.ones(4)))

    def test_synchronization_event_is_bracketed_and_refined(self):
        m=fixture.TwoDriveTests().model();start=d.initial(m);v=np.array(start.v);v[m.mechanical.indices(0)[-1]]=.001;start=h.State(replace(start,v=tuple(v)));ends=[];energy=h.accounted(m,start)
        for dt,count in ((1e-4,1),(5e-5,2)):
            s=start
            for _ in range(count):s=h.step(m,s,dt,clutch_capacities=(1.,0.))
            self.assertEqual(s.modes,(0,2,2,2));self.assertEqual(len(s.events),1);self.assertEqual(s.events[0]['reason'],'zero_slip');self.assertLess(s.events[0]['bracket_end']-s.events[0]['bracket_start'],1e-10)
            self.assertLess(abs(h.accounted(m,s)-energy),1e-7);self.assertGreater(s.drive.friction_heat[0],0.);ends.append(s)
        self.assertLess(abs(ends[0].events[0]['time']-ends[1].events[0]['time']),1e-9);np.testing.assert_allclose(ends[0].drive.v,ends[1].drive.v,atol=1e-8,rtol=0.)


if __name__=='__main__':unittest.main()
