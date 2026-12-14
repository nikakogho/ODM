"""Offline checks of the peak comparison. No integration or local trace files required."""
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import unittest

from scripts import carried_peak as peak


class Pairing(unittest.TestCase):
    def test_original_tolerances_and_incomplete(self):
        a = dict(execution_completed=True, kg=120, input_hash='a', passed_numerical_gates=True,
                 decision={'reduced_pad_case_passed': True},
                 summary=dict(achieved_rise_m=0., maximum_tension_n=1000.,
                              fault_code='NONE', terminal_state='done'))
        b = deepcopy(a)
        b['summary'].update(achieved_rise_m=.002, maximum_tension_n=1002.)
        self.assertTrue(peak.baseline.pair(a, b)['agreement'])
        for field in ('maximum_tension_n', 'achieved_rise_m'):
            with self.subTest(field=field):
                bad = deepcopy(b)
                bad['summary'][field] = math.nextafter(bad['summary'][field], math.inf)
                self.assertFalse(peak.baseline.pair(a, bad)['agreement'])
        b['execution_completed'] = False
        self.assertFalse(peak.baseline.pair(a, b)['agreement'])

    def test_fingerprint_keeps_frames_and_checks(self):
        a = dict(case=dict(frames_hash='a', checks={'row_share': False}), elapsed_wall_s=10)
        b = dict(a, elapsed_wall_s=20, fine_minus_coarse=None)
        self.assertEqual(peak.fingerprint(a), peak.fingerprint(b))
        for field, value in [('frames_hash','b'), ('checks', {'row_share': True})]:
            bad = deepcopy(b)
            bad['case'][field] = value
            self.assertNotEqual(peak.fingerprint(a), peak.fingerprint(bad))


class Receipt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((peak.ROOT/'project/carried-peak.json').read_bytes())
        cls.prior = json.loads(peak.COARSE_RECEIPT.read_bytes())['rows'] + [
            r for r in json.loads(peak.step.RECEIPT.read_bytes())['rows']
            if r['kg']==120 and r['variant']=='retained']

    def test_reproduction(self):
        for key, file in [('primary', peak.step.RECEIPT), ('coarse', peak.COARSE_RECEIPT),
                          ('script', Path(peak.__file__))]:
            self.assertEqual(self.data[key+'_sha256'], sha256(file.read_bytes()).hexdigest())
        self.assertEqual(self.data['limits'], peak.step.LIMITS)
        self.assertEqual([(r['dt_s'],r['sign']) for r in self.data['rows']],
                         [(dt,sign) for dt in (.0005, .00025) for sign in (0,1)])
        for row, old in zip(self.data['rows'], self.prior, strict=True):
            self.assertEqual((row['kg'],row['equipment_kg']), (120,62.14300191))
            self.assertTrue(row['reproduced'])
            self.assertEqual(row['reduced_sha256'], peak.fingerprint(old))
            self.assertEqual(row['archived_reduced_sha256'], row['reduced_sha256'])
            self.assertLess(row['elapsed_wall_s'], 600)
            self.assertTrue(row['numerical'] and row['execution_completed'])
            self.assertIsNone(row['failure'])
            self.assertEqual(row['audit'], old['audit'])
            self.assertEqual(row['setting_hash'], old['setting_hash'])
            for field in ('input_hash','initialization_hash','trajectory_hash','frames_hash',
                          'terminal_state','fault_code','achieved_rise_m','checks'):
                self.assertEqual(row[field], old['case'][field])
            self.assertEqual(row['minimum_share'], old['case']['support']['minimum_share'])
            self.assertEqual(row['checks']['row_share'], row['minimum_share'] >= .10)
            self.assertEqual(row['checks']['row_share'], row['sign']==0)
            self.assertTrue(row['checks']['both_loaded'])

    def test_comparisons(self):
        self.assertEqual([c['sign'] for c in self.data['comparisons']], [0,1])
        for pair in self.data['comparisons']:
            a,b = [r for r in self.data['rows'] if r['sign']==pair['sign']]
            for field in ('input_hash','initialization_hash','setting_hash','terminal_state','fault_code'):
                self.assertEqual(a[field], b[field])
            for r in (a,b):
                self.assertTrue(0 < r['maximum_tension_n'] < math.inf)
            for field, diff, limit in [('maximum_tension_n','peak_difference_n',2.),
                                       ('achieved_rise_m','rise_difference_m',.002)]:
                self.assertEqual(pair[diff], abs(a[field]-b[field]))
                self.assertLessEqual(pair[diff], limit)
            self.assertTrue(pair['reproduced'] and pair['agreement'] and all(pair['checks'].values()))
        self.assertTrue(self.data['verified'])


if __name__ == '__main__':
    unittest.main()
