import unittest
import numpy as np
from scripts import ale_port_phase as p
from scripts.test_carrier_current_join import fixture


class FixedPhaseTests(unittest.TestCase):
    def test_selected_matches_original_instantaneous_solution(self):
        rng=np.random.default_rng(895);m=fixture()
        for i in range(40):
            y=p.current.initial(m,speed=0. if i%4==0 else float(rng.uniform(-.2,.2)))
            y[3:6]=rng.normal(size=3)*.1;y[9:15]=rng.normal(size=6)*.01
            if i%4:y[16:18]=rng.normal(size=2)
            caps=(100.,100.) if i%4==0 else (.02,.03)
            old,report=p.current.evaluate(m,y,.1,caps)
            new,row=p.evaluate(m,y,.1,caps,modes=report['modes'])
            np.testing.assert_allclose(new,old,atol=1e-8,rtol=1e-11);self.assertLess(abs(row['power_residual']),1e-8)

    def test_capacity_and_slip_are_not_silently_reselected(self):
        m=fixture();y=p.current.initial(m,speed=0.)
        with self.assertRaises(p.Transition):p.evaluate(m,y,caps=(0.,0.),modes=(2,0))
        probe,row=p.evaluate(m,y,caps=(0.,0.),modes=(2,0),probe=True)
        self.assertGreater(abs(row['port_forces'][1]),0.)
        y=p.current.initial(m,speed=.1)
        with self.assertRaises(p.Transition):p.evaluate(m,y,caps=(.1,.1),modes=(1,-1))
        _,row=p.evaluate(m,y,caps=(.1,.1),modes=(1,-1),probe=True)
        self.assertLess(row['slip'][0],0.)


if __name__=='__main__':unittest.main()
