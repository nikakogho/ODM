import copy
import json
import unittest
from pathlib import Path
from work import n10_wall_service_figure as figure


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d=json.loads(Path('work/n10-armed-service-normal-v1/summary.json').read_bytes())
    def test_saved_numbers_and_failure_are_preserved(self):
        c=figure.channels(self.d)
        self.assertFalse(self.d['passed'])
        self.assertAlmostEqual(c['time_s'][-1],11.94)
        self.assertAlmostEqual(c['paid_m'][-1],self.d['samples'][-1]['paid_length_m']-self.d['samples'][0]['paid_length_m'])
        self.assertTrue(all(c['target_m']==0.))
        self.assertEqual(c['motor_current_A'][-1],self.d['samples'][-1]['current_A'])
    def test_missing_or_nonfinite_display_rejected(self):
        d=copy.deepcopy(self.d);d['samples'].pop(10)
        with self.assertRaises(ValueError):figure.channels(d)
        d=copy.deepcopy(self.d);d['samples'][10]['current_A']=float('nan')
        with self.assertRaises(ValueError):figure.channels(d)


if __name__=='__main__':unittest.main()
