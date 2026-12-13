import json
import unittest
import numpy as np
from scripts import body_regions as r


class Regions(unittest.TestCase):
    def test_chords_are_pose_frame_invariant(self):
        positions = np.array([[1, 2, 3], [2, 4, 6], [1, 2, 0], [2, 4, 0], [1, 0, 0], [1, 4, 0]])
        points = {k: np.array([v, v @ [[0,-1,0],[1,0,0],[0,0,1]]+5, v], dtype=float)
                  for k, v in zip(r.LABELS, positions)}
        points['LTHI'][2] = np.nan
        np.testing.assert_allclose(r.distances(points), [[3, 6, 2, 1]]*2)

    def test_frozen_pair_directions(self):
        values = np.array([[1, 1, 3, 3], [3, 3, 2, 2], [6, 6, 4, 4]], dtype=float)
        self.assertEqual(r.errors(values, values, r.PAIRS['level'])['rms'], 0)
        self.assertGreater(r.errors(values, values, r.PAIRS['side'])['rms'], 0)
        self.assertGreater(r.errors(values, values[:, [0, 2, 1, 3]], r.PAIRS['level'])['rms'], 0)

    def test_ranking_depends_on_clip_and_units(self):
        data = json.loads((r.motion.ROOT/'project/body-regions.json').read_bytes())
        self.assertEqual(data['hashes'], r.motion.PLAN['files'])
        a, b = data['results'].values()
        self.assertEqual((a['kept'], b['kept']), (4259,4260))
        best = lambda d: min(d, key=lambda k:d[k]['rms'])
        self.assertEqual(best(a['mm']), 'diagonal')
        self.assertEqual(best(b['mm']), 'level')
        self.assertEqual(best(b['percent']), 'diagonal')
