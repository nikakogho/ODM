import unittest
from dataclasses import replace
import numpy as np
from scripts import drivetrain_feasibility_screen as s


class SizingTests(unittest.TestCase):
    def test_power_identity(self):
        for speed in (0,.1,1,3):
            for ratio in (16,20,25,40):
                r=s.evaluate(replace(s.Inputs(),speed=speed),ratio)
                self.assertAlmostEqual(r['electrical_power_W'],r['output_power_W']+r['gear_loss_W']+r['motor_resistive_loss_W'],places=9)

    def test_interval_matches_direct_sweep(self):
        rng=np.random.default_rng(402)
        for _ in range(100):
            p=replace(s.Inputs(),speed=float(rng.uniform(.01,4)),efficiency=float(rng.uniform(.65,.95)),radius=float(rng.uniform(.02,.09)))
            interval=s.ratio_interval(p)
            for ratio in np.linspace(1,100,60):
                expected=interval is not None and interval[0]<=ratio<=interval[1]
                self.assertEqual(s.evaluate(p,float(ratio))['passes_necessary_bounds'],expected)

    def test_zero_speed_and_infeasible_case(self):
        p=replace(s.Inputs(),speed=0);low,high=s.ratio_interval(p);self.assertIsNone(high)
        self.assertTrue(s.evaluate(p,low*1.0001)['passes_necessary_bounds'])
        self.assertIsNone(s.ratio_interval(replace(p,speed=100)))

    def test_invalid_inputs(self):
        for kw in (dict(efficiency=1.1),dict(kv=0),dict(person_mass=True),dict(radius=float('nan')),dict(speed=-1)):
            with self.assertRaises(ValueError):s.Inputs(**kw)


if __name__=='__main__':unittest.main()
