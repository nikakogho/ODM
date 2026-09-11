import unittest
from dataclasses import replace
import numpy as np
from scripts import twin_articulated_drive as d,test_twin_articulated as fixture,test_two_drive_circuit as old_fixture


class ArticulatedDriveTests(unittest.TestCase):
    def model(self):
        mechanical=fixture.ArticulatedTwinTests().model();old=old_fixture.TwoDriveTests().model();return d.Model(mechanical,old.drives)

    def test_current_strap_energy_momenta_and_interval_refinement(self):
        m=self.model();start=d.initial(m,modes=('clutch','brake'),stretch=1.001);energy=d.accounted(m,start);before=d.body.evaluate(m.mechanical,start.q,start.v);ends=[]
        for dt,count in ((1e-5,10),(5e-6,20)):
            s=start
            for _ in range(count):s=d.step(m,s,dt,(-10.,20.))
            self.assertLess(abs(d.accounted(m,s)-energy),1e-7);self.assertLess(s.circuit[0],0.);self.assertGreater(s.circuit[1],0.);after=d.body.evaluate(m.mechanical,s.q,s.v)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)
            ends.append(s)
        for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(ends[0],key),getattr(ends[1],key),atol=1e-8,rtol=0.)

    def test_one_segment_recovers_rigid_person_current_dynamics(self):
        old=old_fixture.TwoDriveTests().model();mm=old.mechanical.mechanical;body=d.body.body.Model((d.body.body.Segment(-1,mm.person_mass,mm.person_inertia),),mm.gravity);cable=d.body.twin.Model(replace(mm,person_mass=0.),old.mechanical.outlets);m=d.Model(d.body.Model(cable,body,backend='compiled'),old.drives);a=d.electrical.initial(old);b=d.initial(m,person_position=mm.person_position)
        # Old coordinates: carrier, person, line0, line1. New: carrier, lines, person.
        permutation=np.r_[np.arange(6),np.arange(12,old.mechanical.size),np.arange(6,12)]
        for _ in range(5):a=d.electrical.step(old,a,1e-5,(-10.,20.));b=d.step(m,b,1e-5,(-10.,20.))
        np.testing.assert_allclose(np.asarray(a.q)[permutation],b.q,atol=1e-12,rtol=0.);np.testing.assert_allclose(np.asarray(a.v)[permutation],b.v,atol=1e-10,rtol=0.);np.testing.assert_allclose(a.circuit,b.circuit,atol=1e-12,rtol=0.)


if __name__=='__main__':unittest.main()
