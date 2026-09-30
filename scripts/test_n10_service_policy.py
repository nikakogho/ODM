from dataclasses import replace
import unittest
from scripts import run_n10_service as reference,n10_service_policy as a


class Tests(unittest.TestCase):
    def test_authorized_sequence_matches_original_nominal_controller(self):
        m,env,state,fixed,_=reference.fixture();s=state.drive
        for travel in (-.1,.1):
            for t in (0.,.1,.2,.4,.8,1.4,1.8,2.,2.15,2.3,3.):
                actual=replace(s,time=t);raw=reference.demand(actual,length=1.,travel=travel,mass=120.)
                expected=reference.control.compensate(raw,float(actual.v[-1])) if .2<=t<2. else raw
                self.assertAlmostEqual(a.force(actual,length=1.,travel=travel,mass=120.,motion_authorized=True,unload_authorized=True),expected,delta=1e-12)
                self.assertEqual(a.target(t,1.,travel),reference.target(t,1.,travel))

    def test_missing_release_does_not_start_target_motion(self):
        m,env,state,fixed,_=reference.fixture();s=replace(state.drive,time=.8)
        actual=a.force(s,length=s.q[6],travel=-.1,mass=120.,motion_authorized=False,unload_authorized=False)
        self.assertAlmostEqual(actual,-120.*9.81,delta=1e-12)
        self.assertNotEqual(actual,a.force(s,length=s.q[6],travel=-.1,mass=120.,motion_authorized=True,unload_authorized=False))

    def test_failed_transfer_retains_motor_force_past_old_unload_time(self):
        m,env,state,fixed,_=reference.fixture();s=replace(state.drive,time=3.)
        held=a.force(s,length=s.q[6],travel=0.,mass=120.,motion_authorized=True,unload_authorized=False)
        self.assertAlmostEqual(held,-120.*9.81,delta=1e-12)
        self.assertEqual(a.force(s,length=s.q[6],travel=0.,mass=120.,motion_authorized=True,unload_authorized=True),0.)
        self.assertEqual(a.force(s,length=s.q[6],travel=0.,mass=120.,motion_authorized=False,unload_authorized=False,preload_failed=True),0.)


if __name__=='__main__':unittest.main()
