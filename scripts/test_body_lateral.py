import json
import unittest
import numpy as np

from scripts import body_lateral as study


class Lateral(unittest.TestCase):
    def test_transfer_not_refitted(self):
        x = np.array([[1., 4.], [2., 5.], [4., 2.], [3., 1.]])
        a, b = (x, x*2+5), (x, x*2+12)
        self.assertAlmostEqual(study.compare(a, b)['independent']['rms'], 7)
        self.assertAlmostEqual(study.compare(a, a)['independent']['rms'], 0)
        for other in ['fixed', 'symmetric', 'opposite']:
            self.assertGreater(study.compare(a, a)[other]['rms'], 0)

    def test_projection_and_missing(self):
        points = [[-1, 0, 0], [1, 0, 0], [1, 2, 0], [-4, 2, 1],
                  [3, 2, 1], [-2, 1, 1], [2, 1, 1]]
        for perpendicular in [True, False]:
            for angle in [0., 1.4]:
                c, s = np.cos(angle), np.sin(angle)
                rotated = np.array(points) @ [[c, s, 0], [-s, c, 0], [0, 0, 1]] + 7
                markers = {k: np.array([v, v]) for k, v in zip(study.LABELS, rotated)}
                markers['RFWT'][1] = np.nan
                x, y = study.project(markers, perpendicular)
                np.testing.assert_allclose(x, [[4, 3]])
                np.testing.assert_allclose(y, [[2, 2]])

    def test_results(self):
        d = json.loads((study.ROOT / 'project/body-lateral.json').read_bytes())
        self.assertEqual(d['hashes'], study.PLAN['files'])
        for cases in d['cases'].values():
            self.assertEqual(sum(c['kept'] for c in cases.values()), 7915)
            for name, case in cases.items():
                self.assertNotEqual(name, case['train'])
                self.assertEqual(case['kept'] + case['omitted'], case['total'])
                models = case['scores']
                for other in ['fixed', 'symmetric', 'opposite']:
                    self.assertLess(models['independent']['rms'], models[other]['rms'])
                    for i in range(2):
                        self.assertLess(models['independent']['sides'][i], models[other]['sides'][i])
