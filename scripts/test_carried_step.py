"""Check the two coarse-step receipts against their unchanged primary records."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from scripts import carried_step as study


class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((study.ROOT/'project/carried-step.json').read_bytes())
        cls.fine = [r for r in json.loads(study.RECEIPT.read_bytes())['rows']
                    if r['variant']=='retained' and r['kg']==120]

    def test_inputs_grid_and_identity(self):
        self.assertEqual(self.data['primary_sha256'],sha256(study.RECEIPT.read_bytes()).hexdigest())
        self.assertEqual(self.data['script_sha256'],sha256(Path(study.__file__).read_bytes()).hexdigest())
        self.assertEqual(self.data['limits'],study.LIMITS)
        self.assertEqual(self.data['primary_dt_s'],.00025)
        self.assertEqual(self.data['coarse_dt_s'],.0005)
        self.assertEqual([r['sign'] for r in self.data['rows']],[0,1])
        for r,f in zip(self.data['rows'],self.fine,strict=True):
            self.assertEqual((r['kg'],r['variant'],r['equipment_kg']),(120,'retained',62.14300191))
            self.assertEqual(r['dt_s'],.0005)
            self.assertEqual(f['dt_s'],.00025)
            self.assertEqual(r['setting_hash'],f['setting_hash'])
            self.assertEqual(r['case']['input_hash'],f['case']['input_hash'])
            self.assertEqual(r['case']['initialization_hash'],f['case']['initialization_hash'])
            self.assertEqual(r['case']['masses'],f['case']['masses'])
            self.assertLess(r['elapsed_wall_s'],600)

    def test_paired_controls_and_differences(self):
        quiet = self.data['rows'][0]['case']
        for r,f in zip(self.data['rows'],self.fine,strict=True):
            a,b = r['case'],f['case']
            self.assertEqual(a['prefix'],quiet['prefix'])
            self.assertEqual(a['prefix']['count'],76)
            self.assertEqual(a['exposure']['amplitude_Nm'],b['exposure']['amplitude_Nm'])
            self.assertTrue(all(v for v in r['audit'].values() if v is not None))
            self.assertEqual(a['checks']['row_share'],a['support']['minimum_share']>=.1)
            comparisons = r['fine_minus_coarse']
            self.assertEqual(comparisons,study.compare(r,f))
            self.assertTrue(all(v for k,v in comparisons.items() if k.startswith('same_')))
            self.assertEqual(a['checks']['row_share'],r['sign']==0)
            self.assertTrue(a['checks']['both_loaded'])
            self.assertTrue(all(a['numerical_gates'].values()))
            self.assertTrue(a['checks']['mission'])
            self.assertAlmostEqual(comparisons['minimum_share_change'],
                                   b['support']['minimum_share']-a['support']['minimum_share'])
            self.assertEqual(comparisons['rise_comparison'],
                             abs(a['achieved_rise_m']-b['achieved_rise_m'])<=.002)
            self.assertIsNone(comparisons['peak_tension_comparison'])

    def test_failed_screen_and_unobserved_rise_stay_visible(self):
        fine = self.fine[0]
        synthetic = deepcopy(fine)
        synthetic['case']['checks']['row_share'] = not fine['case']['checks']['row_share']
        synthetic['case']['achieved_rise_m'] = None
        changes = study.compare(synthetic,fine)
        self.assertFalse(changes['same_share_decision'])
        self.assertIsNone(changes['rise_comparison'])
        self.assertIsNone(changes['achieved_rise_change_m'])
