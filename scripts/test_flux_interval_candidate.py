import unittest
import numpy as np
from scripts.run_supported_flux_reference import fixture
from scripts import flux_interval_candidate as solver


class IntervalTests(unittest.TestCase):
    def test_small_hold_and_slip_intervals_preserve_clock_and_ledgers(self):
        for cap in (100.,150.):
            m,s=fixture(4);a,row=solver.advance(m,s,.0001,brake_capacity=cap);b,next_row=solver.advance(m,a,.0001,brake_capacity=cap)
            self.assertEqual(b.time,.0002);self.assertLess(abs(row['energy_error']),1e-6);self.assertLess(abs(next_row['energy_error']),1e-6);self.assertGreaterEqual(b.physical[-1],a.physical[-1]);self.assertEqual(b.modes,(2,0 if cap==150 else 1))

    def test_actual_current_command_is_integrated_and_bad_interval_rejected(self):
        m,s=fixture(4);a,row=solver.advance(m,s,.0001,duty=.1);self.assertGreater(a.physical[14+24],0.)
        with self.assertRaises(ValueError):solver.advance(m,s,-1.)


if __name__=='__main__':unittest.main()
