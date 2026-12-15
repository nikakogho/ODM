"""Check point correspondence, rigid invariants and the counterexample."""
import unittest

import numpy as np

from scripts import panel_ends as study


class PanelEnds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_reproduction(self):
        self.assertEqual(self.data, study.report())
        self.assertFalse(self.data['sharedChestRim'])
        self.assertIsNone(self.data['fitVerified'])
        self.assertIsNone(self.data['materialStrain'])
        self.assertEqual(len(self.data['drawings']), 13)

    def test_known_transform(self):
        sample = np.random.default_rng(411).normal(size=(45,3))
        rotated = sample[:, [2,0,1]] + [4,-1,8]
        self.assertLess(study.compare(sample, rotated)['endMax'], study.EPS)
        reflected = rotated * [-1,1,1]
        self.assertGreater(np.linalg.norm(study.place(sample, reflected)-reflected), 1.)
        rotated[17,1] += 5
        row = study.compare(sample, rotated)
        self.assertLess(row['endMax'], study.EPS)
        self.assertAlmostEqual(row['interiorMax'], 5.)

    def test_pair_distances(self):
        all_grids = study.grids()
        self.assertEqual(self.data['panels'], all_grids['names'])
        for r, src in zip(self.data['drawings'], all_grids['drawings'], strict=True):
            self.assertEqual(r['id'], src['id'])
            for kind in study.KINDS:
                for i, p in enumerate(r[kind]['panels']):
                    a, b = np.array(src[kind][i]), np.array(src['original'][i])
                    j, k = p['witness']
                    delta = abs(np.linalg.norm(a[j]-a[k])-np.linalg.norm(b[j]-b[k]))
                    self.assertAlmostEqual(delta/2, p['bound'])
                    self.assertLessEqual(p['bound'], p['endMax']+study.EPS)
                    self.assertAlmostEqual(p['endMax'], max(p['waistMax'], p['upperMax']))
                    for row, key in [(0,'waistSpacing'), (40,'upperSpacing')]:
                        def segments(points):
                            return np.linalg.norm(np.diff(points[row:row+5], axis=0), axis=1)
                        gaps = segments(b)-segments(a)
                        np.testing.assert_allclose(p[key], [min(gaps), max(gaps)], atol=1e-10)
                    if r['id'] == 'middle':
                        self.assertLess(p['endMax'], study.EPS)
                    else:
                        self.assertGreater(p['bound'], .44)
                        self.assertGreater(p['upperBound'], .10)
                        self.assertGreater(p['waistBound'], .13)

    def test_counterexample(self):
        self.assertEqual(self.data['exact'], dict(uniform=1, separate=1))
        rows = {r['id']: r for r in self.data['drawings']}
        self.assertEqual([k for k,r in rows.items() if r['separate']['endMax'] >
                          r['uniform']['endMax'] + study.EPS], ['chest-broad'])
        broad = rows['chest-broad']
        self.assertGreater(broad['separate']['bound'], broad['uniform']['endMax'])
        self.assertGreater(broad['separate']['bound'], 2.25)
        self.assertLess(broad['uniform']['endMax'], 1.55)
        self.assertLess(rows['hip-broad']['separate']['endMax'], 3.38)
        self.assertGreater(rows['hip-broad']['separate']['bound'], 2.25)
        self.assertEqual(self.data['stats']['endRms']['improved'], 11)
        for k, count in [('uniform', 7), ('separate', 8)]:
            self.assertEqual(sum(any(p['waistSpacing'][1] > study.EPS for p in r[k]['panels'])
                                 for r in rows.values()), count)
