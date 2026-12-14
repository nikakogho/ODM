import json
import unittest

import numpy as np

from scripts import line_clearance as study


class Clearance(unittest.TestCase):
    def test_closed_segments(self):
        for a, b, c, d, expected in [
            ([0,0,0], [4,0,0], [1,-1,0], [1,2,0], 0),
            ([0,0,0], [4,0,0], [1,-1,2], [1,2,2], 2),
            ([0,0,0], [4,0,0], [5,-1,0], [5,1,0], 1),
            ([0,0,0], [4,0,0], [1,2,0], [6,2,0], 2),
            ([0,0,0], [1,0,0], [2,0,0], [3,0,0], 1),
            ([0,0,0], [0,0,0], [0,3,4], [0,3,4], 5),
            ([2,3,0], [2,3,0], [0,0,0], [4,0,0], 3)]:
            points = np.array([a, b, c, d], dtype=float)
            for order in ([0,1,2,3], [3,2,0,1], [1,0,3,2]):
                self.assertAlmostEqual(study.distance(*points[order]), expected)

    def test_independent_bounded_solution(self):
        from scipy.optimize import lsq_linear
        points = np.random.default_rng(305).normal(size=(4, 100, 3))
        actual = study.distance(*points)
        for got, (a, b, c, d) in zip(actual, points.transpose(1, 0, 2), strict=True):
            solve = lsq_linear(np.array([b-a, c-d]).T, c-a, bounds=(0, 1), method='bvls')
            self.assertTrue(solve.success)
            self.assertAlmostEqual(np.linalg.norm(solve.fun), got, places=9)

    def test_registration(self):
        w = np.array([[[-1.,-1,0],[1,-1,0],[1,1,0]]])
        q = np.array([[0.,1,0],[-1,0,0],[0,0,1]])
        waist = np.concatenate([w, w@q+[1,2,3]])
        shift, r, markers = study.transform(waist, waist, 0)
        np.testing.assert_allclose(shift[1], [1,3,2])
        np.testing.assert_allclose(markers[0,0], [-1,0,-1])
        for angle in (-15, 0, 15):
            shift, r, markers = study.transform(waist, waist, angle)
            np.testing.assert_allclose(markers[1], markers[0]@r[1].T+shift[1], atol=1e-12)

    def test_missing_never_counts_as_clear(self):
        gaps = np.zeros((2*study.N, 4, 2, 6))
        gaps[:study.N] = np.nan
        valid = np.zeros(len(gaps), bool)
        valid[-1] = True
        result = study.summarize(gaps, valid, np.array(['x', 'y']))
        self.assertEqual((result['windows'], result['frames'], result['complete']), (1, 1, 0))
        self.assertEqual(result['rows'][0]['clips']['x'], [0]*4)
        valid[0] = True
        with self.assertRaises(ValueError):
            study.summarize(gaps, valid, np.array(['x', 'y']))

    def test_results(self):
        report = json.loads((study.ROOT/study.OUTPUT).read_bytes())
        self.assertEqual(report['sources'], study.sources())
        self.assertEqual(report['probes'], study.PROBES)
        self.assertEqual(report['settings'], study.SETTINGS)
        for key, scheduled, waist in [('disjoint', 70, 55), ('turns', 16, 16)]:
            group = report[key]
            self.assertEqual((group['scheduled'], group['waist']), (scheduled, waist))
            for c in group['cases'].values():
                ref = c['reference']
                self.assertEqual(c['complete']['frames'], ref['complete']*study.N)
                self.assertEqual(c['linked']['rows'][0], ref['rows'][0])
                self.assertEqual(list(c['common']), list(study.SETTINGS))
                for setting in c['common'].values():
                    self.assertLessEqual(setting['frames'], ref['frames'])
                    self.assertTrue(np.all(np.array(setting['linked']) >= setting['line']))
                for row, linked in zip(ref['rows'], c['linked']['rows'], strict=True):
                    for field in ('frames', 'windows'):
                        self.assertEqual(sorted(row[field]), row[field])
                        self.assertTrue(np.all(np.array(row[field]) <= linked[field]))
                        self.assertLessEqual(linked[field][-1], ref[field])
                    np.testing.assert_array_equal(np.sum(list(row['clips'].values()), 0), row['windows'])
        for kg, expected in [('60', [12,4,1,0]), ('120', [13,4,1,1])]:
            c = report['disjoint']['cases'][kg]
            self.assertEqual([r['windows'][1] for r in c['reference']['rows']], expected)
            self.assertTrue(any(s['line'][-1][0] for s in c['common'].values()))
