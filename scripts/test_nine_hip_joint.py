"""Offline checks of hip-panel clearance joined to the fixed 10 mm stance."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import nine_hip_joint as study


GROUPS = ('original', 'next')
VARIANTS = ('baseline', 'refined', 'bow')
PACKS = ('nominal', 'allowance', 'both')


class Synthetic(unittest.TestCase):
    def test_panel_recovery_can_still_fail_standing(self):
        # Index 0 fails the stance threshold, 1 remains blocked by gear,
        # 2 clears both, and 64 is in a different group. No survey needed.
        sample = [None]*128
        masks = dict(refined={0,1,2,64}, bow=set())
        tables = {(p,e):[70.,60.,60.]+[60.]*61+[None]+[60.]*63
                  for p in PACKS for e in ('base','forward','rearward')}
        with patch.object(study,'shapes',return_value=(sample,{1},masks)), \
             patch.object(study,'intervals',return_value=tables), \
             patch.object(study,'sources',return_value={}):
            rows = study.report(None)['rows']
        first, second = [r for r in rows if r['variant']=='bow']
        self.assertEqual(first['geometryClear'],63)
        self.assertEqual(second['geometryClear'],64)
        for pack in PACKS:
            a, b = first['cases'][pack], second['cases'][pack]
            self.assertEqual((a['allClear'],a['gained'],a['lostAt60'],a['minimumKg']),
                             (62,1,1,70.))
            self.assertEqual((b['allClear'],b['gained'],b['lostAt60'],b['minimumKg']),
                             (63,0,1,None))


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.prior = study.read('project/nine-donning.json')
        cls.hip = study.read('project/nine-hip-cell.json')
        cls.rows = {(r['group'],r['variant']):r for r in cls.data['rows']}

    def test_identity(self):
        pins = self.data['sources']
        self.assertEqual(pins, study.sources())
        self.assertEqual((self.data['drawings'],self.data['wearerKg'],self.data['stepMm']),
                         (128,[60,120],10))
        for key in ('physicalFit','loadedMotion','addedMass'):
            self.assertIsNone(self.data[key])
        root = Path(__file__).resolve().parents[1]
        for name in ('project/nine-donning.json','project/nine-hip-cell.json'):
            self.assertEqual(pins[name], sha256((root/name).read_bytes()).hexdigest())
        self.assertCountEqual([(r['group'],r['variant']) for r in self.data['rows']],
                              product(GROUPS, VARIANTS))

    def test_original_fixed_setting(self):
        for group in GROUPS:
            old = self.prior[group]['fixed10']
            row = self.rows[group,'baseline']
            for key in ('harness','gear','geometryClear'):
                self.assertEqual(row[key], old[key])
            for pack in PACKS:
                new, ref = row['cases'][pack], old['cases'][pack]
                for key in ('allClear','minimumKg','lostAt60'):
                    self.assertEqual(new[key], ref[key])
                for edge in ('forward','rearward'):
                    self.assertEqual(new[edge], ref[edge]['allClear'])

    def test_changed_panel_preserves_unrelated_conflicts(self):
        basic, full = self.hip['harnessMisses']
        for variant, misses in zip(VARIANTS, (basic['before'],full['before'],full['after']),
                                   strict=True):
            self.assertEqual(sum(self.rows[g,variant]['harness'] for g in GROUPS), misses)
        for group in GROUPS:
            base, refined, bow = (self.rows[group,v] for v in VARIANTS)
            self.assertEqual(bow['harness'], full[group])
            self.assertLessEqual(base['harness'], refined['harness'])
            self.assertEqual(full['added'], 0)
            self.assertLessEqual(bow['harness'], refined['harness'])

    def test_joint_pass_and_heel_direction(self):
        for row in self.rows.values():
            n = row['geometryClear']
            self.assertEqual(row['gear'], 0)
            self.assertEqual(n + row['harness'], 64)
            cases = row['cases']
            for key in ('allClear','forward','rearward'):
                a, b, joint = (cases[p][key] for p in PACKS)
                self.assertTrue(max(0, a+b-n) <= joint <= min(a,b) <= max(a,b) <= n)
            for case in cases.values():
                self.assertTrue(case['forward'] <= case['allClear'] <= case['rearward'])
                self.assertEqual(case['lostAt60'], n-case['allClear'])
                minimum = case['minimumKg']
                self.assertTrue(60 <= minimum <= 120)
                self.assertAlmostEqual(minimum*10,round(minimum*10))
                self.assertEqual(minimum == 60, case['lostAt60'] == 0)
            self.assertEqual(cases['both']['minimumKg'],
                             max(cases[p]['minimumKg'] for p in PACKS[:2]))

    def test_recovery_requires_standing(self):
        for group in GROUPS:
            ref = self.rows[group,'refined']
            for variant in VARIANTS:
                row = self.rows[group,variant]
                recovered = row['geometryClear']-ref['geometryClear']
                for pack in PACKS:
                    before, after = ref['cases'][pack], row['cases'][pack]
                    gain, loss = after['gained'], after['lost']
                    self.assertEqual(loss, 0)
                    self.assertTrue(0 <= gain <= recovered)
                    self.assertEqual(after['allClear'],before['allClear']+gain-loss)
                    self.assertEqual(recovered-gain,after['lostAt60']-before['lostAt60'])
                    for field in ('forward','rearward'):
                        self.assertTrue(0 <= after[field]-before[field] <= recovered)
                    self.assertGreaterEqual(after['minimumKg'],before['minimumKg'])


if __name__=='__main__':
    unittest.main()
