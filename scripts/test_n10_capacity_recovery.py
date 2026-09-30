from dataclasses import replace
import unittest
import numpy as np
from scripts import n05_stiff_interval as stiff,n10_capacity_events as events,test_n10_pneumatic_join as pneumatic_fixture,test_n10_thermal_feedback as thermal_fixture
from experiments import variational_electrical as d,variational_hybrid as h,variational_environment as e


class Tests(unittest.TestCase):
    def test_pad_contact_activation_moving_and_stationary(self):
        for speed in (0.,.1):
            m,s,fixed=pneumatic_fixture.Tests().fixture();env=e.Environment(m.mechanical,())
            gas=list(s.pneumatic_state);gas[4]=1e-5;gas[5]=-.01
            v=list(s.v);v[6]=speed;s=replace(s,pneumatic_state=tuple(gas),v=tuple(v))
            self.assertEqual(d.capacity_limits(m,s.thermal_energy,(0.,None),s.pneumatic_state)[1],0.)
            self.assertGreater(d.activation_margin(m,s,(0.,None),1),0.)
            end,row=stiff.advance(m,env,h.State(s),.001,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=1e-8,maximum_step=1e-5)
            self.assertEqual(row['event'],'brake_activation');self.assertLess(end.drive.time,.001)
            self.assertAlmostEqual(end.drive.pneumatic_state[4],0.,delta=1e-10)
            after,join=events.transition(m,env,end,row['event'],caps=(0.,None),fixed=fixed)
            self.assertNotEqual(after.modes[1],2)
            self.assertEqual(after.events[-1]['reason'],'capacity_activation')
            if speed:
                self.assertEqual(after.modes[1],1)
                later,row=stiff.advance(m,env,after,1e-5,fixed=fixed,clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=1e-8,maximum_step=1e-6)
                self.assertGreater(later.drive.brake_heat,after.drive.brake_heat)
            else:self.assertEqual(after.modes[1],0)

    def test_thermal_recovery_event_matches_exact_cooling(self):
        m,s=thermal_fixture.Tests().fixture();capacity=list(m.thermal.capacity_J_K);capacity[7]=1.
        conductance=[0.]*9;conductance[7]=100.
        p=replace(m.thermal,capacity_J_K=tuple(capacity),conductance_W_K=tuple(conductance),ambient_K=300.)
        m=replace(m,thermal=p);stored=list(s.thermal_energy);stored[7]=300.
        v=list(s.v);v[6]=.01;s=replace(s,thermal_energy=tuple(stored),v=tuple(v))
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1));env=e.Environment(m.mechanical,())
        expected=-np.log((p.shutdown_K[7]-300.)/300.)/100.
        end,row=stiff.advance(m,env,h.State(s),.002,fixed=fixed,clutch_capacity=0.,brake_capacity=10.,isolated=True,tolerance=1e-8,maximum_step=.0001)
        self.assertEqual(row['event'],'brake_activation');self.assertAlmostEqual(end.drive.time,expected,delta=1e-8)
        after,_=events.transition(m,env,end,row['event'],caps=(0.,10.),fixed=fixed)
        self.assertEqual(after.modes[1],1)

    def test_open_mode_cannot_silently_ignore_positive_capacity(self):
        m,s=thermal_fixture.Tests().fixture();env=e.Environment(m.mechanical,())
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        with self.assertRaises(h.Transition) as found:h.fixed_check(m,s,(0.,10.),(2,2),env,fixed)
        self.assertEqual(found.exception.reason,'capacity_activation')
        self.assertIsNone(d.activation_margin(m,s,(0.,0.),1))


if __name__=='__main__':unittest.main()
