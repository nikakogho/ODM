from dataclasses import replace
import math,unittest
import numpy as np
from scripts import adaptive_trial as a


class AdaptiveTests(unittest.TestCase):
    def test_finite_acceleration_jump_resolves_without_relaxing_error(self):
        crossing=1.23456789e-5;acceleration=10000.;duration=.0001
        def advance(state,dt):
            time,velocity=state
            values=[acceleration if time+offset>=crossing else 0. for offset in (0.,dt/2,dt/2,dt)]
            return np.array((time+dt,velocity+dt*(values[0]+2*values[1]+2*values[2]+values[3])/6))
        with self.assertRaises(RuntimeError):a.step(advance,np.zeros(2),duration,lambda x:x,tolerances=a.Tolerances(minimum_step=1e-10,maximum_depth=16))
        end,statistics=a.step(advance,np.zeros(2),duration,lambda x:x)
        self.assertLess(abs(end[1]-acceleration*(duration-crossing)),3e-8)
        self.assertLessEqual(statistics['largest_accepted_error'],1.);self.assertLess(statistics['calls'],512)

    def test_capture_and_miss_are_different_topologies_even_at_identical_coordinates(self):
        from experiments.test_variational_capture import CaptureTests
        _,_,_,state=CaptureTests().fixture()
        missed=replace(state,crossed=True,anchor=None)
        captured=replace(missed,anchor=(0.,0.,0.))
        self.assertEqual(a.lifecycle_vector(missed),a.lifecycle_vector(captured))
        self.assertNotEqual(a.lifecycle_topology(missed),a.lifecycle_topology(captured))
        def advance(s,dt):return captured if dt>.075 else missed
        with self.assertRaises(RuntimeError):
            a.step(advance,state,.1,a.lifecycle_vector,topology=a.lifecycle_topology,tolerances=a.Tolerances(maximum_calls=3))

    def test_smooth_reference_accuracy_and_rejections(self):
        def rk4(x,dt):
            f=lambda x:2*x;k1=f(x);k2=f(x+dt*k1/2);k3=f(x+dt*k2/2);k4=f(x+dt*k3)
            return x+dt*(k1+2*k2+2*k3+k4)/6
        end,stats=a.step(rk4,1.,1.,lambda x:[x]);self.assertLess(abs(end-math.exp(2)),2e-7)
        self.assertGreater(stats['rejected'],0);self.assertLessEqual(stats['largest_accepted_error'],1.)

    def test_exact_constant_velocity_needs_three_calls(self):
        end,stats=a.step(lambda x,dt:x+dt,0.,.1,lambda x:[x]);self.assertEqual(end,.1);self.assertEqual(stats['calls'],3);self.assertEqual(stats['rejected'],0)

    def test_budget_exhaustion_never_returns_fake_success(self):
        with self.assertRaises(RuntimeError):a.step(lambda x,dt:x*(1+dt),1.,1.,lambda x:[x],tolerances=a.Tolerances(maximum_calls=3))

    def test_nonfinite_and_bad_configuration_rejected(self):
        with self.assertRaises(ValueError):a.Tolerances(absolute=0.)
        with self.assertRaises(ValueError):a.step(lambda x,dt:float('nan'),0.,.1,lambda x:[x])

    def test_capture_state_and_energy_survive_adaptive_trials(self):
        from experiments.test_variational_capture import CaptureTests
        from experiments import variational_capture as c
        m,base,r,state=CaptureTests().fixture();energy=c.accounted(m,base,r,state)
        end,stats=a.step(lambda s,dt:c.step(m,base,r,s,dt),state,.0001,a.lifecycle_vector,topology=a.lifecycle_topology)
        self.assertTrue(end.crossed);self.assertFalse(end.failed);self.assertEqual(len(end.events),1)
        self.assertLess(abs(c.accounted(m,base,r,end)-energy),1e-7)
        self.assertIsNone(state.anchor);self.assertEqual(state.events,())

    def test_substep_timestamp_roundoff_does_not_change_physical_state(self):
        from experiments.test_variational_capture import CaptureTests
        from experiments import variational_capture as c
        m,base,r,state=CaptureTests().fixture()
        state=replace(state,hybrid=replace(state.hybrid,drive=replace(state.hybrid.drive,time=.5569)))
        # A cheap exact physical identity isolates repeated clock addition.
        def advance(s,dt):return replace(s,hybrid=replace(s.hybrid,drive=replace(s.hybrid.drive,time=s.hybrid.drive.time+dt)))
        end,stats=a.lifecycle_step(advance,state,.0001)
        self.assertEqual(end.hybrid.drive.time,state.hybrid.drive.time+.0001)
        self.assertEqual(a.lifecycle_vector(end),a.lifecycle_vector(state));self.assertEqual(end.events,state.events)

    def test_tiny_calendar_remainder_must_pass_error_check(self):
        end,stats=a.step(lambda x,dt:x+dt,.557-1.5e-14,1.5e-14,lambda x:[x])
        self.assertAlmostEqual(end,.557,places=15);self.assertEqual(stats['accepted'],1)
        with self.assertRaises(RuntimeError):a.step(lambda x,dt:x+1.,0.,1e-14,lambda x:[x])

    def test_fixed_clock_and_adaptive_remainders_survive_ten_thousand_steps(self):
        from experiments.test_variational_capture import CaptureTests
        from experiments import variational_supervisor as clock
        _,_,_,state=CaptureTests().fixture();p=clock.Parameters();s=clock.State()
        def advance(x,dt):return replace(x,hybrid=replace(x.hybrid,drive=replace(x.hybrid.drive,time=x.hybrid.drive.time+dt)))
        count=0
        while state.hybrid.drive.time<1.-1e-12:
            now=state.hybrid.drive.time;s=clock.update(p,s,time=now,capture_time=None,tension=0.,payout_speed=0.,hook_speed=0.,gear_line_speed=0.)
            dt=min(.0001,clock.step_limit(p,s,now),1.-now)
            state,_=a.lifecycle_step(advance,state,dt);count+=1
            self.assertLess(count,11000)
        self.assertEqual(s.next_tick,1000);self.assertAlmostEqual(state.hybrid.drive.time,1.,places=12)


if __name__=='__main__':unittest.main()
