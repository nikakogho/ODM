import json
import unittest
import numpy as np

from scripts import harness_shoulders as h


class Shoulders(unittest.TestCase):
    def test_rigid_transforms_and_omissions(self):
        row = np.array([[-1,0,0],[1,0,0],[0,0,4],[0,1,4],[0,0,1],
                        [0,1,3],[-2,0,3],[2,0,3],[-3,0,5],[3,0,1]], dtype=float)
        moved = row @ [[0,0,1],[0,1,0],[-1,0,0]]+11
        data = {k:np.array([a,b,a]) for k,a,b in zip(h.LABELS,row,moved,strict=True)}
        data['STRN'][2] = np.nan
        frames, raised = h.coordinates(data)
        np.testing.assert_array_equal(raised,[1,1])
        for frame in frames.values():
            np.testing.assert_allclose(frame[0],frame[1])
        data['LSHO'][1] += [0,2,0]
        scores = h.compare((frames, raised),h.coordinates(data))
        for result in scores.values():
            self.assertEqual(result['all']['rms'],1.)
            self.assertIsNone(result['both']['rms'])
        with self.assertRaises(ValueError):
            h.unit(np.zeros((1,3)))

    def test_results(self):
        data = json.loads((h.motion.ROOT/'project/harness-shoulders.json').read_bytes())
        self.assertEqual(data['files'],h.motion.PLAN['files'])
        for name, case in data['cases'].items():
            self.assertNotEqual(case['train'],name)
            for model in case['results'].values():
                n = model['all']['n']
                self.assertEqual(n,sum(model[k]['n'] for k in ['neither','one','both']))
                self.assertEqual(n+case['skipped'],4346 if name=='01_02' else 4298)
            waist = case['results']['waist']
            self.assertGreater(waist['both']['rms'],waist['neither']['rms'])
