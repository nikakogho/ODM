"""Offline checks of the frozen two-position rule and independent rank slices."""
from hashlib import sha256
import unittest
from unittest.mock import patch

from scripts import nine_row_choice as study


MODES = ('fixed10', 'fixed20', 'standing', 'reserve')
SAMPLES = ('original', 'next')
SHAPES = ('baseline', 'combined')


class StandingChoice(unittest.TestCase):
    def test_disjoint_ranks_and_mass_pairing(self):
        ids = sorted(range(5428), key=lambda i: sha256(('ODM-414:'+str(i)).encode()).hexdigest())
        self.assertEqual(study.ranks(5428), ids[:128])
        self.assertFalse(set(ids[:64]) & set(ids[64:128]))
        # Distinctive synthetic dimensions and masses make a shifted join visible.
        records = [dict({k: i for k in study.pilot.survey.rig.MM}, mass=600+i%601)
                   for i in range(5428)]
        with patch.object(study.pilot.survey, 'survey', return_value=records):
            sample = study.sample()
        self.assertEqual(len(sample), 128)
        for v, i in zip(sample, ids[:128], strict=True):
            self.assertEqual(v['kg'], (600+i%601)/10)
            self.assertEqual(v['profile']['stature'], i)

    def test_truth_table(self):
        for mask in range(8):
            blocked = {s for i, s in enumerate((10, 20, 25)) if mask & (1 << i)}
            expected = {'fixed10': 10, 'fixed20': 20, 'standing': 10 if 20 in blocked else 20,
                        'reserve': 10 if blocked & {20, 25} else 20}
            for mode, value in expected.items():
                self.assertEqual(study.choose(blocked.copy(), mode), value)

    def test_mesh_union_and_frozen_choice(self):
        # The 20 mm pose is blocked only on the fine grid at standing.
        # After selecting 10, a conflict on the coarse grid at the last
        # pose must still count. A duplicated scene counts once.
        def scene():
            return {key: dict(harness=[], hits=[False]*3) for key in SHAPES}
        raw = [{g: [scene() for _ in range(27)] for g in ('28', '56')} for _ in range(64)]
        raw[0]['56'][0]['combined']['hits'][1] = True
        for grid in ('28', '56'):
            raw[0][grid][26]['combined']['hits'][0] = True
        raw[1]['28'][0]['combined']['hits'][2] = True
        raw[1]['28'][1]['combined']['hits'][1] = True
        raw[2]['56'][26]['combined']['hits'][2] = True
        raw[3]['28'][0]['combined']['hits'] = [True, True, True]
        raw[3]['56'][1]['combined']['harness'] = ['example']
        raw[4]['28'][1]['combined']['harness'] = ['example']
        raw[4]['56'][1]['combined']['harness'] = ['example']
        gear, harness = study.masks(raw, 'combined')
        self.assertEqual(study.masks(raw, 'baseline'), ({10:set(), 20:set(), 25:set()}, set()))
        self.assertEqual(gear[10], {(0, 26), (3, 0)})
        self.assertEqual(gear[20], {(0, 0), (1, 1), (3, 0)})
        self.assertEqual(harness, {(3, 1), (4, 1)})
        margins = {s: [[1, 1] for _ in raw] for s in (10, 20)}
        # A late 25 hit cannot force drawing 2 to use 10. Exactly zero fails.
        margins[10][2] = [-1, -2]
        margins[20][5] = [0, 1]
        margins[10][1] = [-1, -1]
        for mode, selected, blocked, failures, all_failed in [
                ('standing', 62, 3, 1, 0), ('reserve', 61, 2, 2, 1)]:
            result = study.evaluate(gear, harness, {('nominal', '60'): margins}, mode)
            self.assertEqual(result['chosen20'], selected)
            self.assertEqual(result['gear'], blocked)
            self.assertEqual(result['gearScenes'], blocked)
            self.assertEqual(result['standingGear'], 1)
            self.assertEqual(result['laterOnly'], blocked-1)
            self.assertEqual(result['geometryClear'], 64-blocked-1)
            case = result['cases']['nominal']['60']
            self.assertEqual((case['failAny'], case['failAll']), (failures, all_failed))
            self.assertEqual((case['gearAndStance'], case['allClear']), (60, 59))


class Report(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_scope(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertEqual((d['seed'], d['drawingsPerGroup'], d['posesPerDrawing']), ('ODM-414:', 64, 27))
        for field in ('loadedMotion', 'frameClearance', 'addedMass', 'physicalFit'):
            self.assertIsNone(d[field])
        for key in SAMPLES:
            self.assertCountEqual(d[key], SHAPES)
            for shape in SHAPES:
                self.assertCountEqual(d[key][shape], MODES)

    def test_original_fixed_controls(self):
        old = study.read('project/nine-row-step.json')
        first = self.data['original']['baseline']
        for s in (10, 20):
            ref, = [v for v in old['results'] if v['order'] == 'LBD' and v['stepMm'] == s]
            actual = first['fixed'+str(s)]
            self.assertEqual(actual['gear'], ref['drawings'])
            self.assertEqual(actual['gearScenes'], ref['scenes'])
            self.assertEqual(actual['standingGear'], ref['standing'])
            self.assertEqual(actual['harness'], old['harnessDrawings'])
            for pack, cases in ref['cases'].items():
                for mass, stats in cases.items():
                    for k, v in stats.items():
                        self.assertAlmostEqual(actual['cases'][pack][mass][k], v, places=9)
        self.assertEqual(first['standing']['chosen20'], 18)
        self.assertEqual(first['standing']['gear'], 0)
        together = study.read('project/nine-bands-together.json')
        self.assertEqual(self.data['original']['combined']['standing']['harness'],
                         together['all']['all']['harness']['either']['drawings']['after'])

    def test_masks(self):
        for sample in SAMPLES:
            for shape in SHAPES:
                methods = self.data[sample][shape]
                self.assertEqual(methods['fixed10']['chosen20'], 0)
                self.assertEqual(methods['fixed20']['chosen20'], 64)
                selected = methods['standing']['chosen20']
                self.assertEqual(selected, 64-methods['fixed20']['standingGear'])
                self.assertLessEqual(methods['reserve']['chosen20'], selected)
                fixed = methods['fixed10']
                for mode in MODES:
                    row = methods[mode]
                    gear, harness = row['gear'], row['harness']
                    self.assertEqual(harness, fixed['harness'])
                    self.assertEqual(row['harnessScenes'], fixed['harnessScenes'])
                    self.assertEqual(row['standingGear']+row['laterOnly'], gear)
                    self.assertTrue(64-gear-harness <= row['geometryClear'] <= 64-max(gear, harness))
                    self.assertTrue(0 <= row['standingGear'] <= gear <= 64)
                    self.assertTrue(gear <= row['gearScenes'] <= 27*gear)
                    if mode in ('standing', 'reserve'):
                        self.assertLessEqual(row['standingGear'], fixed['standingGear'])
                        self.assertLessEqual(gear-row['standingGear'],
                                             sum(methods[m]['gear']-methods[m]['standingGear']
                                                 for m in ('fixed10', 'fixed20')))
                    self.assertCountEqual(row['cases'], ('nominal', 'allowance'))
                    for pack, cases in row['cases'].items():
                        self.assertCountEqual(cases, ('paired', '60', '120'))
                        for mass, case in cases.items():
                            fail, viable = case['failAny'], case['gearAndStance']
                            self.assertEqual(fail > 0, case['minMm'] <= 0)
                            self.assertTrue(0 <= case['failAll'] <= fail <= 64)
                            self.assertTrue(64-gear-fail <= viable <= 64-max(gear, fail))
                            self.assertTrue(viable-harness <= case['allClear'] <= min(viable, 64-harness))
                            self.assertTrue(row['geometryClear']-fail <= case['allClear']
                                            <= row['geometryClear'])
                            lo, hi = [methods[k]['cases'][pack][mass] for k in ('fixed10', 'fixed20')]
                            self.assertTrue(lo['minMm'] <= case['minMm'] <= hi['minMm'])
                            self.assertTrue(hi['failAny'] <= fail <= lo['failAny'])
                            other = self.data[sample]['baseline'][mode]
                            if mode.startswith('fixed'):
                                for k in ('minMm', 'failAny', 'failAll'):
                                    self.assertEqual(case[k], other['cases'][pack][mass][k])


if __name__ == '__main__':
    unittest.main()
