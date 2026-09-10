from dataclasses import replace
import unittest
from . import variational_supervisor as s


class SupervisorTests(unittest.TestCase):
    def observation(self):return dict(capture_time=None,tension=0.,payout_speed=0.,hook_speed=0.,gear_line_speed=0.)

    def test_command_is_held_between_ticks(self):
        p=s.Parameters();state=s.update(p,s.State(),time=0.,**self.observation())
        self.assertEqual(state.next_tick,1)
        # Intermediate solver steps must not resample or mutate control.
        for time in (.0001,.00025,.0009):self.assertEqual(s.update(p,state,time=time),state)
        self.assertAlmostEqual(s.step_limit(p,state,.00025),.00075)

    def test_refinement_does_not_change_number_or_values_of_samples(self):
        p=s.Parameters();final=[]
        for subdivisions in (1,2,10):
            state=s.State()
            for tick in range(10):
                for i in range(subdivisions):state=s.update(p,state,time=(tick+i/subdivisions)*p.period,**self.observation())
            final.append(state)
        self.assertEqual(final[0],final[1]);self.assertEqual(final[1],final[2]);self.assertEqual(final[0].next_tick,10)

    def test_skipped_tick_and_missing_command_rejected(self):
        p=s.Parameters()
        with self.assertRaises(ValueError):s.update(p,s.State(),time=.0001,**self.observation())
        with self.assertRaises(ValueError):s.validate(p,s.State(next_tick=1),0.)
        with self.assertRaises(ValueError):s.step_limit(p,s.State(),0.)

    def test_restart_preserves_next_tick_and_held_command(self):
        p=s.Parameters();state=s.update(p,s.State(),time=0.,**self.observation());clone=replace(state)
        self.assertEqual(s.update(p,state,time=.001,**self.observation()),s.update(p,clone,time=.001,**self.observation()))


if __name__=='__main__':unittest.main()
