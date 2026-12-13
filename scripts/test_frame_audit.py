"""Exercise the scheduler's two distinct terminal cases without any integration."""
from collections import Counter
from copy import deepcopy
import json
import unittest

from scripts.frame_audit import classify,ROOT


def example():
    frames = [dict(elapsed_s=t,com_m=[t],com_velocity_m_per_s=[0],fault='NONE')
              for t in (0,.02,.04)]
    samples = [dict(elapsed_i2_2c_s=t,com_m=[t],com_velocity_m_per_s=[0],fault_code='NONE')
               for t in (0,0,.02,.04)]
    return dict(frames=frames,samples=samples,
                summary=dict(elapsed_time_s=.04,completed=True,fault_code='NONE',final_com_m=[.04]))


class Alignment(unittest.TestCase):
    def test_paired_or_duplicate(self):
        trace = example()
        self.assertEqual(classify(trace)['kind'],'paired')
        trace['frames'].append(deepcopy(trace['frames'][-1]))
        self.assertEqual(classify(trace)['kind'],'duplicate')
        trace['frames'][-1]['com_velocity_m_per_s'] = [1]
        with self.assertRaises(ValueError):
            classify(trace)

    def test_separate_unsampled_fault(self):
        trace = example()
        trace['summary'].update(elapsed_time_s=.048,completed=False,fault_code='FAULT',final_com_m=[.048])
        trace['frames'].append(dict(elapsed_s=.048,com_m=[.048],com_velocity_m_per_s=[0],fault='FAULT'))
        before = deepcopy(trace)
        info = classify(trace)
        self.assertEqual(info['kind'],'unsampled_fault')
        self.assertFalse(info['terminal_sensor_available'])
        self.assertEqual(trace,before)
        trace['summary']['completed'] = True
        with self.assertRaises(ValueError):
            classify(trace)

    def test_missing_samples(self):
        for removed in (2,3):
            trace = example()
            trace['samples'].pop(removed)
            with self.assertRaises(ValueError):
                classify(trace)
        trace = example()
        trace['frames'].pop(1)
        trace['samples'].pop(2)
        with self.assertRaises(ValueError):
            classify(trace)

    def test_receipts(self):
        results = json.loads((ROOT/'work/frame-audit-v1/summary.json').read_bytes())
        self.assertEqual(Counter(r['kind'] for r in results),dict(paired=10,duplicate=2,unsampled_fault=4))
        self.assertEqual(len(set(r['file'] for r in results)),16)
        for r in results:
            self.assertEqual(r['terminal_sensor_available'],r['last_sample_s']==r['terminal_s'])
            self.assertEqual(r['kind']=='unsampled_fault',r['last_sample_s']<r['terminal_s'])
            self.assertLess(r['terminal_s']-r['last_sample_s'],.02)
            self.assertEqual(len(r['trajectory_hash']),64)
