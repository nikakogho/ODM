import unittest
from dataclasses import replace
import numpy as np
from scripts import twin_articulated_hybrid as h,test_twin_articulated_drive as fixture


class HybridTests(unittest.TestCase):
    def test_free_static_recovery_and_capacity_drop(self):
        m=fixture.ArticulatedDriveTests().model();d=h.drive
        for modes,clutch,brake in ((('free','free'),(0.,0.),(0.,0.)),(('clutch','brake'),(10.,0.),(0.,10.))):
            start=d.initial(m,modes=modes)
            a=d.step(m,start,1e-5,(-10.,20.),clutch_capacities=clutch,brake_capacities=brake)
            b=h.step(m,h.State(start),1e-5,requests=(-10.,20.),clutch_capacities=clutch,brake_capacities=brake)
            for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(a,key),getattr(b.drive,key),atol=1e-11,rtol=0.)
        s=h.step(m,h.State(d.initial(m)),1e-5,clutch_capacities=(10.,10.),brake_capacities=(10.,10.),requests=(-10.,20.))
        s=h.step(m,s,1e-5,clutch_capacities=(0.,10.),brake_capacities=(0.,10.),requests=(-10.,20.))
        self.assertEqual(s.modes[:2],(2,2));self.assertTrue(s.events)

    def test_asymmetric_heat_energy_momentum_and_refinement(self):
        m=fixture.ArticulatedDriveTests().model();d=h.drive;start=d.initial(m);v=np.array(start.v)
        for i in (0,1):v[m.mechanical.cable.indices(i)[-1]]=1. if i==0 else -2.
        start=h.State(replace(start,v=tuple(v)));energy=h.accounted(m,start);before=d.body.evaluate(m.mechanical,start.drive.q,start.drive.v);ends=[]
        for dt,count in ((1e-5,10),(5e-6,20)):
            s=start
            for _ in range(count):s=h.step(m,s,dt,clutch_capacities=(.1,.2))
            self.assertGreater(s.drive.friction_heat[0],0.);self.assertGreater(s.drive.friction_heat[2],0.)
            self.assertEqual(s.drive.friction_heat[1]+s.drive.friction_heat[3],0.)
            self.assertLess(abs(h.accounted(m,s)-energy),1e-7)
            after=d.body.evaluate(m.mechanical,s.drive.q,s.drive.v)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)
            ends.append(s)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(ends[0].drive,key),getattr(ends[1].drive,key),atol=1e-8,rtol=0.)

    def test_synchronization_event_and_projection(self):
        m=fixture.ArticulatedDriveTests().model();start=h.drive.initial(m);v=np.array(start.v);v[m.mechanical.cable.indices(0)[-1]]=.001
        start=h.State(replace(start,v=tuple(v)));energy=h.accounted(m,start);ends=[]
        for dt,count in ((1e-4,1),(5e-5,2)):
            s=start
            for _ in range(count):s=h.step(m,s,dt,clutch_capacities=(1.,0.))
            self.assertEqual(s.modes,(0,2,2,2));self.assertEqual(len(s.events),1)
            self.assertEqual(s.events[0]['reason'],'zero_slip');self.assertLess(s.events[0]['bracket_end']-s.events[0]['bracket_start'],1e-10)
            self.assertLess(abs(h.accounted(m,s)-energy),1e-7);ends.append(s)
        np.testing.assert_allclose(ends[0].drive.v,ends[1].drive.v,atol=1e-8,rtol=0.)
        self.assertLess(abs(ends[0].events[0]['time']-ends[1].events[0]['time']),1e-9)

    def test_one_segment_rigid_hybrid_recovery(self):
        old=fixture.old_fixture.TwoDriveTests().model();d=h.drive;mm=old.mechanical.mechanical
        person=d.body.body.Model((d.body.body.Segment(-1,mm.person_mass,mm.person_inertia),),mm.gravity)
        cable=d.body.twin.Model(replace(mm,person_mass=0.),old.mechanical.outlets)
        m=d.Model(d.body.Model(cable,person,backend='compiled'),old.drives)
        a=h.rigid.State(d.electrical.initial(old));b=h.State(d.initial(m,person_position=mm.person_position))
        permutation=np.r_[np.arange(6),np.arange(12,old.mechanical.size),np.arange(6,12)]
        for _ in range(5):
            a=h.rigid.step(old,a,1e-5,clutch_capacities=(.1,.2),requests=(-10.,20.))
            b=h.step(m,b,1e-5,clutch_capacities=(.1,.2),requests=(-10.,20.))
        for key in ('q','v'):np.testing.assert_allclose(np.asarray(getattr(a.drive,key))[permutation],getattr(b.drive,key),atol=1e-10,rtol=0.)
        np.testing.assert_allclose(a.drive.circuit,b.drive.circuit,atol=1e-12,rtol=0.)
        self.assertEqual(a.modes,b.modes)


if __name__=='__main__':unittest.main()
