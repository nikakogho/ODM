import json
import unittest
import numpy as np
from scripts import harness_omit as o


class Omission(unittest.TestCase):
    def test_no_target_in_inputs(self):
        for t in o.TARGETS:
            for group in o.features(t).values():
                self.assertNotIn(t,group)
        with self.assertRaises(ValueError):
            o.errors(None,None,'stature',['stature'])

    def test_no_in_sample_prediction(self):
        a = np.arange(160,dtype=float).reshape(20,8)
        folds = np.arange(20)%5
        a[0,2] += 100
        errors = o.errors(a,folds,'waistcircumference',['kg10'])
        self.assertAlmostEqual(errors[0],100)
        self.assertAlmostEqual(errors[5],0)

    def test_counts_and_columns(self):
        d = json.loads((o.chart.ROOT/'project/harness-omit.json').read_bytes())
        self.assertEqual(sum(d['fold_counts']),5428)
        self.assertEqual(len(d['fold_counts']),5)
        for key, modes in d['results'].items():
            for mode, row in modes.items():
                self.assertEqual(row['columns'],o.features(key)[mode])
                self.assertEqual(row['overall']['n'],sum(v['n'] for v in row['by_file'].values()))
                self.assertGreater(row['overall']['p90'],row['overall']['median'])
