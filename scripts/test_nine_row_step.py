"""Offline staggered-row controls, including mesh and cross-setting counterexamples."""
import unittest
from unittest.mock import patch

from scripts import nine_row_step as study
from scripts.test_nine_rows import verify_layout


class PairedMasks(unittest.TestCase):
    def test_strict_same_setting_and_drawings(self):
        # Synthetic margins indexed by a fictitious stature. At the first setting
        # only drawing 0 clears. Drawing 1 clears in the middle. Drawing 2 passes
        # stance only at the last setting, where the gear hits on just one grid.
        sample = [dict(kg=70, profile=dict(stature=1500+i), planeMm=155) for i in range(64)]
        frames = {'nominal': [0, 1]}

        def margins(rows, models, mass, off):
            self.assertEqual(off, 10)
            step = models
            threshold = [0, 5, 10, 10]+[15]*60
            return [[1, int(s <= step)] for s in threshold]

        def scene(i, j, g):
            middle = ['4 / body / Trunk'] if i == 0 and j in (0, 1) else []
            last = []
            if i == 1 and j == 7:
                # Both meshes hit at the same pose, on different named pairs.
                last = ['4 / body / Trunk' if g == '28' else '7 / harness / Chest']
            if i == 2 and g == '56' and j == 26:
                last = ['8 / body / L arm']
            return dict(harness=['example'] if i == 3 and j == 4 and g == '28' else [],
                        hits=[[], middle, last])

        raw = [dict(plane=155, **{g: [scene(i, j, g) for j in range(27)]
                                  for g in ('28', '56')}) for i in range(64)]
        ctrl = dict(drawings=dict(after=1), after=1, byName=dict(example=dict(after=1)))
        archive = {m: {'10': dict(minMm=0, failAny=63, failAll=0)} for m in study.rows.stance.MASSES}
        refs = {study.dip.OUTPUT: {'all': {'harness': {'either': ctrl}}},
                study.rows.OUTPUT: dict(orders={'LDB': {'nominal': archive}}, gearKg={})}
        with patch.multiple(study, ORDERS=('LDB',), STEPS=(0, 5, 10), sources=lambda: {},
                            evaluate=lambda *args: raw, read=refs.__getitem__), \
             patch.multiple(study.rows, paired=lambda: sample, geometry=lambda order, s: s,
                            shift=lambda items, pack: items, moved=lambda f, s: s, margins=margins), \
             patch.object(study.rows.stance, 'templates', return_value=(frames, 0)):
            data = study.report()
        _, mid, last = data['results']
        self.assertEqual((mid['drawings'], mid['scenes'], mid['standing'], mid['both']), (1, 2, 1, 2))
        self.assertEqual((last['drawings'], last['scenes'], last['standing'], last['both']), (2, 2, 0, 1))
        self.assertEqual(len(last['pairs']), 3)
        self.assertEqual(mid['pairs'], {'4 / body / Trunk': 2})
        case = last['cases']['nominal']['60']
        self.assertEqual((case['gearAndStance'], case['allClear']), (2, 1))
        self.assertEqual(data['hindsight']['nominal']['60'], {'gearAndStance': 3, 'allClear': 2})


class RowSteps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.base = study.read(study.rows.OUTPUT)

    def test_layout_and_baselines(self):
        d = self.report
        self.assertEqual(d['sources'], study.sources())
        self.assertEqual(d['gearKg'], self.base['gearKg'])
        self.assertEqual((d['drawings'], d['scenes'], d['harnessDrawings']), (64, 64*27, 21))
        self.assertEqual(d['harnessDrawings'],
                         study.read(study.dip.OUTPUT)['all']['harness']['either']['drawings']['after'])
        for k in ('frameClearance', 'addedMass', 'addedCost', 'loadedMotion', 'fitVerified'):
            self.assertIsNone(d[k])
        self.assertEqual([(r['order'], r['stepMm']) for r in d['results']],
                         [(k, s) for k in ('LDB', 'LBD') for s in range(0, 31, 5)])
        self.assertEqual(d['results'][0]['drawings'], 0)
        for r in d['results']:
            verify_layout(self, r['order'], r['stepMm'])
            if r['stepMm'] == 0:
                for pack, cases in r['cases'].items():
                    for mass, counts in cases.items():
                        ref = self.base['orders'][r['order']][pack][mass]['10']
                        for k, v in ref.items():
                            self.assertAlmostEqual(counts[k], v, places=8)

    def test_overlap_and_hindsight_limits(self):
        d = self.report
        self.assertCountEqual(d['hindsight'], ('nominal', 'allowance'))
        for r in d['results']:
            gear = r['drawings']
            self.assertTrue(0 <= r['standing'] <= gear <= 64)
            self.assertTrue(gear <= r['scenes'] <= gear*27)
            self.assertTrue(0 <= r['both'] <= r['scenes'])
            self.assertLessEqual(r['scenes'], sum(r['pairs'].values()))
            for name, value in r['pairs'].items():
                self.assertTrue(4 <= int(name.split(' / ')[0]) <= 8)
                self.assertTrue(0 < value <= r['scenes'])
            for pack, cases in r['cases'].items():
                self.assertCountEqual(cases, ('paired', '60', '120'))
                for mass, counts in cases.items():
                    fail = counts['failAny']
                    self.assertTrue(0 <= counts['failAll'] <= fail <= 64)
                    self.assertEqual(counts['minMm'] <= 0, fail > 0)
                    viable = counts['gearAndStance']
                    self.assertTrue(64-gear-fail <= viable <= 64-max(gear, fail))
                    self.assertTrue(viable-21 <= counts['allClear'] <= min(viable, 43))
                    best = d['hindsight'][pack][mass]
                    self.assertTrue(viable <= best['gearAndStance'] <= 64)
                    self.assertTrue(counts['allClear'] <= best['allClear'] <= 43)
                    self.assertTrue(0 <= best['gearAndStance']-best['allClear'] <= 21)
        for pack, cases in d['hindsight'].items():
            for mass in cases:
                for order in ('LDB', 'LBD'):
                    series = [r['cases'][pack][mass] for r in d['results'] if r['order'] == order]
                    for first, second in zip(series, series[1:]):
                        self.assertLess(first['minMm'], second['minMm'])
                        self.assertGreaterEqual(first['failAny'], second['failAny'])


if __name__ == '__main__':
    unittest.main()
