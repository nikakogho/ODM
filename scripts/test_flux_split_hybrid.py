import unittest
from dataclasses import replace
import numpy as np
from scripts import flux_split_hybrid as h


class SplitHybridTests(unittest.TestCase):
    def test_invalid_modes_ledgers_and_stiff_interval_rejected(self):
        m=h.drive.Model();s=h.initial(m)
        for bad in (replace(s,time=-1.),replace(s,modes=(4,0)),replace(s,numerical_defect=float('nan')),replace(s,events=(None,))):
            with self.assertRaises(ValueError):h.step(m,bad,1e-5)
        stiff=replace(m,mechanical=replace(m.mechanical,material=replace(m.mechanical.material,ea=2.5e6),cells=512))
        with self.assertRaises(ValueError):h.step(stiff,h.initial(stiff,length=.1),1e-5)

    def test_clutch_synchronization_is_bracketed_with_heat(self):
        m=h.drive.Model();s=h.initial(m,speed=0.,gradient=(1.,0.,0.));y=np.array(s.physical);size=14+6*m.mechanical.cells;y[size+2]=.001;s=replace(s,physical=tuple(y));before=h.accounted(m,s)
        end=h.step(m,s,1e-5,caps=(1.,0.));self.assertEqual(end.modes,(0,2));self.assertTrue(end.events);self.assertGreater(end.physical[14+6*m.mechanical.cells+13],0.);self.assertLess(abs(h.accounted(m,end)-before),1e-6)

    def test_capacity_drop_releases_previously_held_reel(self):
        m=h.drive.Model();s=h.initial(m,speed=0.);s=h.step(m,s,1e-5,caps=(0.,1.));self.assertEqual(s.modes,(2,0))
        end=h.step(m,s,1e-5,caps=(0.,.001));self.assertEqual(end.modes,(2,1));self.assertGreater(end.physical[7],0.);self.assertEqual(end.events[-1]['kind'],'interval_reselection')

    def test_braking_half_step_matches_event_and_complete_state(self):
        m=h.drive.Model();start=h.initial(m,speed=.001,gradient=(1.,0.,0.));ends=[]
        for dt in (1e-5,5e-6):
            s=start
            for _ in range(round(.001/dt)):s=h.step(m,s,dt,caps=(0.,1.))
            ends.append(s)
        self.assertEqual(ends[0].modes,(2,0));np.testing.assert_allclose(ends[0].physical,ends[1].physical,atol=1e-7,rtol=0.)
        self.assertEqual(len(ends[0].events),len(ends[1].events));self.assertLess(abs(ends[0].events[0]['time']-ends[1].events[0]['time']),1e-9)


if __name__=='__main__':unittest.main()
