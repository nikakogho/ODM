import json,time,unittest
from pathlib import Path
import numpy as np
from scripts import n10_sequenced_disconnect_reference as sequence


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checkpoint=json.loads(Path('work/n10-continuous-retrieve-v1/isolation.json').read_bytes())
        cls.model=cls.checkpoint['runtime']['payload']['model']
        cls.origin=sequence.ref.state(cls.checkpoint['runtime']['payload']['state'])

    def test_unsupported_initial_motion_and_timing_rejected(self):
        for hold in (0.,2.,-.1):
            with self.assertRaises(ValueError):sequence.run_case(self.model,self.origin,hold,1e-8,time.perf_counter()+10)
        origin=self.origin.copy();origin[3]=1e-9
        with self.assertRaises(ValueError):sequence.run_case(self.model,origin,.5,1e-8,time.perf_counter()+10)

    def test_no_reset_held_constraint_and_heat(self):
        before=self.origin.copy()
        h,r=sequence.run_case(self.model,self.origin,.5,1e-8,time.perf_counter()+30)
        np.testing.assert_array_equal(self.origin,before)
        np.testing.assert_array_equal(h[0,:5],before)
        np.testing.assert_array_equal(h[:501,1],np.full(501,before[1]))
        np.testing.assert_array_equal(h[:501,3],np.zeros(501))
        self.assertLessEqual(r['maximum_energy_error_J'],1e-9)
        self.assertGreater(h[-1,5],0.)
        self.assertEqual(h[-1,6],0.)
        self.assertTrue(r['ready_last_100ms'])

    def test_short_hold_is_a_real_counterexample(self):
        _,r=sequence.run_case(self.model,self.origin,.1,1e-8,time.perf_counter()+30)
        self.assertFalse(r['ready_last_100ms'])
        self.assertGreater(r['peak_gear_speed_last_100ms'],.001)
        self.assertLessEqual(r['maximum_energy_error_J'],1e-9)


if __name__=='__main__':unittest.main()
