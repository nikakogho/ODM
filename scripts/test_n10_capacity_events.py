from dataclasses import replace
import unittest
from scripts import n10_capacity_events as events,test_n10_thermal_feedback as fixture
from experiments import variational_hybrid as h


class Tests(unittest.TestCase):
    def fixture(self):
        m,s=fixture.Tests().fixture();env=fixture.Load(m.mechanical.size)
        fixed=tuple(i for i in range(m.mechanical.size) if i not in (6,m.mechanical.size-2,m.mechanical.size-1))
        return m,s,env,fixed

    def test_capacity_uses_actual_hot_state_and_reports_bracket(self):
        m,s,env,fixed=self.fixture();s=fixture.Tests().hot(m,s,7)
        before=h.State(replace(s,mode='brake'),(2,0))
        after,row=events.transition(m,env,before,'brake_capacity',caps=(0.,10.),fixed=fixed)
        self.assertEqual(after.modes[1],2);self.assertEqual(after.drive.mode,'free')
        self.assertAlmostEqual(row['bracket_s'],1e-8,places=15)
        self.assertLess(abs(row['energy_error_J']),1e-6)
        self.assertEqual(after.events[-1]['reason'],'capacity')

    def test_zero_speed_projects_and_recaptures(self):
        m,s,env,fixed=self.fixture();before=h.State(s,(2,1))
        after,row=events.transition(m,env,before,'brake_zero_slip',caps=(0.,10.),fixed=fixed)
        self.assertEqual(after.modes[1],0);self.assertEqual(after.drive.mode,'brake')
        self.assertEqual(after.drive.time,s.time);self.assertEqual(row['bracket_s'],0.)

    def test_bad_event_and_large_bracket_rejected(self):
        m,s,env,fixed=self.fixture()
        with self.assertRaises(ValueError):events.transition(m,env,h.State(s,(2,0)),'foo',caps=(0.,10.),fixed=fixed)
        with self.assertRaises(ValueError):events.transition(m,env,h.State(s,(2,0)),'brake_capacity',caps=(0.,10.),fixed=fixed,bracket_s=1e-3)


if __name__=='__main__':unittest.main()
