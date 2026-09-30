import unittest
from types import SimpleNamespace
import numpy as np
from work.n09_slack_cell_events import event_functions


class CellEvents(unittest.TestCase):
    def test_sides_directions_and_independent_closures(self):
        events=event_functions(lambda d:np.array([0.,0.]),3.,[True,False])
        self.assertEqual([x[2] for x in events],[-1,1])
        self.assertGreater(events[0][1](SimpleNamespace(time=3.)),0.)
        self.assertLess(events[1][1](SimpleNamespace(time=3.)),0.)
        self.assertEqual(events[0][1](SimpleNamespace(time=3.1)),0.)

    def test_finite_strains_and_state_are_not_nudged(self):
        d=SimpleNamespace(time=3.,q=(1.,2.));events=event_functions(lambda d:np.array([.1,-.1]),3.,[True,False])
        self.assertEqual(events[0][1](d),.1);self.assertEqual(events[1][1](d),-.1);self.assertEqual(d.q,(1.,2.))


if __name__=='__main__':unittest.main()
