from dataclasses import replace
import unittest
import numpy as np
from scripts import n10_service_schedule as a,n10_service_policy as old,run_n10_service as service


class Tests(unittest.TestCase):
    def test_default_matches_existing_provenance_controller(self):
        _,_,state,_,_=service.fixture();p=a.Schedule()
        for t in np.linspace(0.,3.,301):
            s=replace(state.drive,time=float(t))
            for move,unload in ((True,True),(False,True),(True,False),(False,False)):
                args=dict(length=1.,travel=-.1,mass=120.,motion_authorized=move,unload_authorized=unload)
                self.assertAlmostEqual(p.force(s,**args),old.force(s,**args),delta=1e-9)
        self.assertAlmostEqual(p.end,3.)

    def test_scaled_derivatives_speed_and_continuity(self):
        p=a.Schedule(motion_duration_s=1.5);travel=.4
        self.assertAlmostEqual(p.target(p.motion_start+.75,1.,travel)[1],.5)
        for t in (p.motion_start+.2,p.motion_start+.8,p.motion_end-.1):
            h=1e-5;left=p.target(t-h,1.,travel);right=p.target(t+h,1.,travel);actual=p.target(t,1.,travel)
            self.assertAlmostEqual((right[0]-left[0])/(2*h),actual[1],delta=1e-8)
            self.assertAlmostEqual((right[1]-left[1])/(2*h),actual[2],delta=1e-8)
        for t,position in ((p.motion_start,1.),(p.motion_end,1.4)):
            self.assertAlmostEqual(p.target(t,1.,travel)[0],position)
            self.assertAlmostEqual(p.target(t,1.,travel)[1],0.)
            self.assertAlmostEqual(p.target(t,1.,travel)[2],0.)

    def test_epoch_translation_no_state_reset(self):
        _,_,s,_,_=service.fixture();p=a.Schedule();later=a.Schedule(start_s=7.)
        args=dict(length=1.,travel=.1,mass=120.,motion_authorized=True,unload_authorized=False)
        for t in (.1,.5,1.,2.5):
            self.assertAlmostEqual(p.force(replace(s.drive,time=t),**args),later.force(replace(s.drive,time=t+7.),**args),delta=1e-9)
        self.assertAlmostEqual(later.end,10.)

    def test_reject_undefined_phases(self):
        for kw in ({'start_s':-1.},{'motion_duration_s':0.},{'settle_s':float('nan')},
                   {'unload_s':True},{'hold_s':.015}):
            with self.assertRaises(ValueError):a.Schedule(**kw)
        with self.assertRaises(ValueError):a.Schedule().target(float('inf'),1.,.1)


if __name__=='__main__':unittest.main()
