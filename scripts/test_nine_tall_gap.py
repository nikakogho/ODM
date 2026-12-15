"""Offline registration and independent box-distance checks for both tall frames."""
from itertools import product
import unittest

import numpy as np
from scipy.optimize import minimize_scalar

from scripts import nine_tall_gap as study


def segment_gap(span, centre, half):
    a, b = span

    def distance(u):
        point = a+u*(b-a)
        return np.linalg.norm(np.maximum(abs(point-centre)-half, 0.))

    best = minimize_scalar(distance, method='bounded', bounds=(0., 1.),
                           options={'xatol': 1e-11})
    return min(best.fun, distance(0), distance(1))


class TallFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.parts = {kg: study.controls(kg) for kg in (60, 120)}

    def test_registration(self):
        report = self.report
        self.assertEqual(report['sources'], study.sources())
        self.assertEqual((report['shape'], report['radiusMm']), ('tall', 10))
        self.assertAlmostEqual(report['gearKg'], 30.511495584)
        self.assertEqual((report['frameSegments'], report['boxes']), (16, 9))
        self.assertEqual(len(report['controls']), 2)
        for ref, kg, expected in zip(report['controls'], (60, 120), (35.677437565, 27.759924934), strict=True):
            parts, start, check = self.parts[kg]
            self.assertEqual(check, ref)
            self.assertEqual((ref['kg'], ref['staticEndpoints']), (kg, 5))
            self.assertLess(ref['maxDifferenceMm'], 1e-8)
            self.assertEqual(parts[0].shape, (16, 2, 3))
            self.assertAlmostEqual(start['start'], expected)
        for k in ('physicalFit', 'pricedDrive', 'flexibility', 'bodyClearance'):
            self.assertIsNone(report[k])

    def test_coverage(self):
        motion = study.read('project/nine-tall-motion.json')
        self.assertEqual(self.report['failedStarts'], motion['failedStarts'])
        traces = {(r['kg'], r['dt']): r for r in motion['rows']}
        rows = self.report['rows']
        self.assertCountEqual([(r['kg'], r['dt']) for r in rows],
                              product((60, 120), (.00025, .0005)))
        self.assertEqual(len({r['rawHash'] for r in rows}), 4)
        for r in rows:
            dt = r['dt']
            trace = traces[r['kg'], dt]
            for key in ('rawHash', 'planeMm', 'order', 'stepMm'):
                self.assertEqual(r[key], trace[key])
            self.assertEqual((r['case'], r['planeMm'], r['order'], r['stepMm']),
                             ('revised', 160, 'LBD', 10))
            for key in ('stage', 'stop', 'endS'):
                self.assertEqual(r[key], trace['summary'][key])
            self.assertAlmostEqual(r['startMm'], self.parts[r['kg']][1]['start'], places=6)
            if r['stage'] == 'complete':
                self.assertEqual((r['endS'], r['stop']), (24, None))
            else:
                self.assertTrue(r['stop'])
            missing = int(bool(r['stop'] and r['stop'].startswith('Floor solve returned')))
            self.assertEqual(r['samples'], round(r['endS']/dt)+1-missing)
            self.assertEqual(r['lastSampleS'], (r['samples']-1)*dt)

    def test_global_distance_at_witness(self):
        for row in self.report['rows']:
            parts, _, _ = self.parts[row['kg']]
            w = row['witness']
            lo, hi = row['rangeRad']
            self.assertTrue(0 <= w['tick'] < row['samples'])
            self.assertEqual(w['s'], w['tick']*row['dt'])
            self.assertTrue(lo <= w['angleRad'] <= hi)
            self.assertLessEqual(row['upperMm']-row['lowerMm'], study.gap.TOL)
            self.assertTrue(row['lowerMm'] <= row['upperMm'] <= w['minBoxMm']+1e-8)
            self.assertEqual(row['clearsRadius'], row['lowerMm'] > 10)
            for sample in np.linspace(lo, hi, 9):
                self.assertGreaterEqual(study.gap.closest(parts, sample)['minBoxMm'], row['lowerMm'])
            # Optimize all 144 pairs at the recorded pitch without the
            # analytic partition used by the main segment-distance function.
            spans = parts[0] @ study.frame.d.c.basis(w['angleRad'])
            gaps = np.array([[segment_gap(span, centre, half)
                              for centre, half in zip(parts[1], parts[2]/2, strict=True)]
                             for span in spans])
            self.assertAlmostEqual(gaps.min(), w['minBoxMm'], places=6)
            self.assertAlmostEqual(gaps[w['span'], w['box']], w['minBoxMm'], places=6)
            self.assertEqual(np.sum(gaps <= 10), w['withinRadius'])


if __name__ == '__main__':
    unittest.main()
