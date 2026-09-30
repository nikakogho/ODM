import time
import unittest
import numpy as np
from scripts import run_n10_supply_relief as r


class Tests(unittest.TestCase):
    def test_inlet_event_independent_of_chambers(self):
        p=r.plant.Parameters();y=r.plant.initial(p);g=p.supply.caliper
        y[3]=(g.ambient_pressure+700000)*g.reservoir_volume/(g.gamma-1)
        events=r.pressure_events(p)
        self.assertLess(events[0](0.,y),0.)
        self.assertTrue(all(e(0.,y)>0 for e in events[1:]))
        self.assertTrue(all(e.terminal and e.direction==-1 for e in events))
        with self.assertRaises(ValueError):r.simulate(p,y,'healthy',1e-7,time.perf_counter()+10)

    def test_each_chamber_is_independent(self):
        p=r.plant.Parameters();g=p.supply.caliper;events=r.pressure_events(p)
        for i in range(p.supply.count):
            y=r.plant.initial(p);j=5+8*i;volume=g.dead_volume+g.piston_area*y[j+2]
            y[j+1]=(g.ambient_pressure+700000)*volume/(g.gamma-1)
            failures=[k for k,e in enumerate(events) if e(0.,y)<0]
            self.assertEqual(failures,[i+1])

    def test_tank_is_not_caliper_inlet(self):
        p=r.plant.Parameters();y=r.plant.initial(p);y[:2]*=2
        self.assertTrue(np.all(r.pressure_gauges(p,y)<100*6894.757293))


if __name__=='__main__':unittest.main()
