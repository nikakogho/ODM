"""Offline registration, coverage and geometric witnesses for the heavy frame."""
from itertools import product
import unittest

import numpy as np
from scipy.optimize import minimize_scalar

from scripts import nine_row_heavy_gap as study


class HeavyGap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.frame, cls.starts, cls.checks = study.controls()

    def test_registration(self):
        d = self.report
        self.assertEqual(d['sources'], study.sources())
        self.assertEqual((d['kg'], d['shape'], d['radiusMm']), (120, 'short', 10))
        self.assertAlmostEqual(d['gearKg'], 30.511495584)
        self.assertEqual((d['frameSegments'], d['boxes'], d['staticEndpoints']), (16, 9, 5))
        self.assertEqual(self.frame.shape, (16, 2, 3))
        self.assertLess(d['maxDifferenceMm'], 1e-8)
        self.assertEqual(self.checks['staticEndpoints'], 5)
        self.assertAlmostEqual(self.starts['control']['start'], 23.2479836699)
        self.assertAlmostEqual(self.starts['revised']['start'], 25.9971173788)
        for k in ('physicalFit', 'pricedDrive', 'flexibility', 'bodyClearance'):
            self.assertIsNone(d[k])

    def test_motion_coverage(self):
        d = self.report
        prior = study.read('project/nine-row-heavy-motion.json')
        traces = {(v['case'], v['dt']): v for v in prior['rows']}
        self.assertCountEqual([(v['case'], v['dt']) for v in d['rows']],
                              product(('control', 'revised'), (.00025, .0005)))
        self.assertEqual(len({v['rawHash'] for v in d['rows']}), 4)
        for row in d['rows']:
            self.assertRegex(row['rawHash'], r'^[0-9a-f]{64}$')
            trace = traces[row['case'], row['dt']]
            for k in ('rawHash', 'planeMm', 'order', 'stepMm'):
                self.assertEqual(row[k], trace[k])
            for k in ('stage', 'stop', 'endS'):
                self.assertEqual(row[k], trace['summary'][k])
            self.assertEqual(row['planeMm'], 155)
            self.assertEqual((row['order'], row['stepMm']),
                             ('LDB', 0) if row['case'] == 'control' else ('LBD', 10))
            self.assertAlmostEqual(row['startMm'], self.starts[row['case']]['start'], places=6)
            self.assertEqual(row['lastSampleS'], (row['samples']-1)*row['dt'])
            self.assertLessEqual(row['lastSampleS'], row['endS']+1e-9)
            if row['stage'] == 'complete':
                self.assertIsNone(row['stop'])
                self.assertEqual(row['endS'], 24)
                self.assertEqual(row['samples'], 1+round(24/row['dt']))
            else:
                self.assertTrue(row['stop'])
                self.assertAlmostEqual(row['endS']-row['lastSampleS'],
                                       row['dt'] if row['stop'].startswith('Floor solve returned') else 0)

    def test_witness_using_scalar_minimization(self):
        for row in self.report['rows']:
            parts = study.gap.layout(self.frame, row['order'], row['stepMm'], row['planeMm'])
            witness = row['witness']
            self.assertTrue(0 <= witness['tick'] < row['samples'])
            self.assertEqual(witness['s'], witness['tick']*row['dt'])
            lo, hi = row['rangeRad']
            self.assertTrue(lo <= witness['angleRad'] <= hi)
            self.assertLessEqual(row['upperMm']-row['lowerMm'], study.gap.TOL)
            self.assertTrue(row['lowerMm'] <= row['upperMm'] <= witness['minBoxMm']+1e-8)
            self.assertEqual(row['clearsRadius'], row['lowerMm'] > 10)
            for angle in np.linspace(lo, hi, 9):
                self.assertGreaterEqual(study.gap.closest(parts, angle)['minBoxMm'], row['lowerMm'])
            # Independently minimize the distance from the witness segment to
            # its box without using nine_levels.box_distance's candidate cuts.
            rotation = study.frame.d.c.basis(witness['angleRad'])
            a, z = self.frame[witness['span']] @ rotation
            centre, half = parts[1][witness['box']], parts[2][witness['box']]/2

            def distance(t):
                x = a+t*(z-a)
                return np.linalg.norm(x-np.clip(x, centre-half, centre+half))

            value = minimize_scalar(distance, bounds=(0., 1.), method='bounded').fun
            self.assertAlmostEqual(min(value, distance(0), distance(1)), witness['minBoxMm'], places=6)
            self.assertAlmostEqual(distance(witness['fraction']), witness['minBoxMm'])


if __name__ == '__main__':
    unittest.main()
