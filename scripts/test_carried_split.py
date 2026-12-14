"""Check the split comparison offline without integrating a new trajectory."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from scripts import carried_split as split


class Allocation(unittest.TestCase):
    def test_configuration_is_isolated(self):
        cfg = dict(person=dict(lower_fraction=.50), equipment=dict(lower_fraction=.45, mass_kg=66.743))
        before = deepcopy(cfg)
        baseline = split.primary.configuration(cfg, 62.143)
        for f in split.PLAN['alternatives']:
            expected = deepcopy(baseline)
            expected['equipment']['lower_fraction'] = f
            with split.allocation(f):
                self.assertEqual(split.primary.configuration(cfg, 62.143), expected)
                self.assertEqual(split.primary.PLAN['equipment_lower'], f)
            self.assertEqual(cfg, before)
            self.assertEqual(split.primary.configuration(cfg, 62.143), baseline)
            self.assertEqual(split.primary.PLAN['equipment_lower'], .45)
        with self.assertRaises(ValueError), split.allocation(.6):
            pass


class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((split.BASE.parent/'carried-split.json').read_bytes())
        cls.rows = cls.data['rows']

    def test_source_and_mass(self):
        self.assertEqual(self.data['script_sha256'], sha256(Path(split.__file__).read_bytes()).hexdigest())
        self.assertEqual(self.data['reference_sha256'], sha256(split.BASE.read_bytes()).hexdigest())
        self.assertEqual(self.data['protocol'], split.PLAN)
        self.assertEqual(len(self.rows), 8)
        for r in self.rows:
            self.assertEqual((r['kg'], r['equipment_kg']), (120, 62.14300191))
            self.assertAlmostEqual(r['masses']['lower_mass_kg'], 120*.55+r['equipment_kg']*r['lower'])
            self.assertAlmostEqual(r['masses']['total_mass_kg'], 120+r['equipment_kg'])
            self.assertTrue(all(v for k, v in r['audit'].items() if k != 'prior_reproduction'))
            self.assertIsNone(r['audit']['prior_reproduction'])
            self.assertTrue(r['checks']['mission'] and r['numerical'] and r['execution_completed'])
            self.assertFalse(r['checks']['matched_start'])
            self.assertIsNone(r['failure'])
            self.assertEqual(r['support']['loss_evaluations'], [0, 0])
            self.assertEqual(r['checks']['row_share'], r['support']['minimum_share'] >= .1)
            self.assertEqual(r['checks']['row_share'], r['sign'] == 0 or r['lower'] == .5)
            self.assertEqual(len(r['label_differences']), 1)

    def test_paired_time_steps(self):
        pairs = self.data['pairs']
        self.assertEqual({(p['lower'], p['sign']) for p in pairs}, {(f, s) for f in (.4, .5) for s in (0, 1)})
        for pair in pairs:
            a, b = [r for r in self.rows if r['lower'] == pair['lower'] and r['sign'] == pair['sign']]
            self.assertEqual([a['dt_s'], b['dt_s']], [.0005, .00025])
            for key in ('input_hash', 'setting_hash', 'initialization_hash', 'fault_code', 'terminal_state'):
                self.assertEqual(a[key], b[key])
            self.assertTrue(pair['agreement'] and all(pair['checks'].values()))
            self.assertEqual(pair['share_difference'], abs(a['support']['minimum_share']-b['support']['minimum_share']))
            self.assertEqual(pair['meets_share_at_both'], a['checks']['row_share'] and b['checks']['row_share'])
            self.assertEqual(pair['rise_difference_m'], abs(a['achieved_rise_m']-b['achieved_rise_m']))
            self.assertEqual(pair['peak_difference_n'], abs(a['maximum_tension_n']-b['maximum_tension_n']))
            self.assertLessEqual(pair['rise_difference_m'], .002)
            self.assertLessEqual(pair['peak_difference_n'], 2)
        self.assertEqual(len({r['setting_hash'] for r in self.rows}), 2)
