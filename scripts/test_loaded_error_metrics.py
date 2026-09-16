import unittest
import numpy as np
from scripts import loaded_error_metrics as metrics


class ErrorMetricsTests(unittest.TestCase):
    def test_distinct_units_and_mesh_current_offsets(self):
        a=np.zeros((2,36+6*8));b=np.zeros((2,36+6*16));b[1,16]=.02;b[1,1]=.000001;b[1,24+6*16]=.1
        result=metrics.compare(dict(cells=8,samples=a.tolist()),dict(cells=16,samples=b.tolist()))
        self.assertEqual(result['motor_rate_rad_s'],.02);self.assertEqual(result['body_position_m'],.000001)
        self.assertEqual(result['current_A'],.1);self.assertEqual(result['legacy_mixed_coordinate'],16)

    def test_incomplete_or_nonfinite_samples_rejected(self):
        good=dict(cells=8,samples=np.zeros((2,84)))
        for bad in (dict(cells=16,samples=good['samples']),dict(cells=8,samples=np.zeros((3,84))),dict(cells=8,samples=np.full((2,84),np.nan))):
            with self.assertRaises(ValueError):metrics.compare(good,bad)


if __name__=='__main__':unittest.main()
