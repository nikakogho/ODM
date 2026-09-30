from dataclasses import asdict
from types import SimpleNamespace
import unittest
import numpy as np
from scripts import n10_absolute_schedule as a,n10_transfer_timing as t


class Tests(unittest.TestCase):
    def test_actual_off_grid_epoch_and_full_hold(self):
        epoch=4.145397968957847;p=a.Schedule(start_s=epoch,motion_duration_s=1.5,settle_s=.9)
        self.assertEqual(p.start_s,epoch);self.assertAlmostEqual(p.end,epoch+4.)
        transfer=t.Transfer(p).authorize(epoch+3.15,True).isolate(epoch+3.45,True)
        self.assertAlmostEqual(transfer.completion,epoch+4.15)
        self.assertEqual(a.Schedule(**asdict(p)),p)
    def test_force_and_target_translation_without_clock_change(self):
        p=a.Schedule(motion_duration_s=1.5,settle_s=.9);epoch=4.145397968957847;later=a.Schedule(start_s=epoch,motion_duration_s=1.5,settle_s=.9)
        for time in np.linspace(0.,4.,401):
            for motion,unload in ((False,False),(True,False),(True,True)):
                s=SimpleNamespace(time=float(time),q=[0.]*6+[1.1],v=[0.]*6+[.04,.2]);ss=SimpleNamespace(**{**vars(s),'time':float(time)+epoch})
                kw=dict(length=1.,travel=.4,mass=120.,motion_authorized=motion,unload_authorized=unload)
                self.assertAlmostEqual(p.force(s,**kw),later.force(ss,**kw),delta=1e-9)
                np.testing.assert_allclose(p.target(float(time),1.,.4),later.target(float(time)+epoch,1.,.4),atol=1e-12,rtol=0.)
    def test_grid_aligned_legacy_behavior_unchanged(self):
        for epoch in (0.,4.,8.):
            p=a.Schedule(start_s=epoch);old=a.GridSchedule(start_s=epoch)
            self.assertEqual(asdict(p),asdict(old));self.assertEqual(p.end,old.end)
    def test_invalid_epoch_or_phase_rejected(self):
        for kw in ({'start_s':-1.},{'start_s':True},{'start_s':float('nan')},{'start_s':float('inf')},{'hold_s':.015},{'unload_s':0.}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):a.Schedule(**kw)

    def test_phase_roundoff_does_not_round_physical_clock_or_widen_switch(self):
        p=a.Schedule(start_s=4.145397968957847,motion_duration_s=1.5,settle_s=.9)
        kw=dict(length=1.,travel=.4,mass=120.,motion_authorized=True,unload_authorized=True)
        def state(time):return SimpleNamespace(time=time,q=[0.]*6+[1.1],v=[0.]*6+[.04,.2])
        s=state(p.start_s+3.);original=s.time
        self.assertAlmostEqual(p.force(s,**kw),-120*9.81,delta=1e-9);self.assertEqual(s.time,original)
        before=state(p.start_s+3.-1e-7)
        self.assertGreater(abs(p.force(before,**kw)+120*9.81),100.)


if __name__=='__main__':unittest.main()
