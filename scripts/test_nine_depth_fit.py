"""Offline checks on the paired survey comparison and its missing-scene rules."""
from collections import Counter
import unittest

from scripts import nine_depth_fit as fit


class SurveyDepth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fit.read(fit.OUTPUT)
        cls.control = fit.read(fit.chest.OUTPUT)

    def test_sample_and_scope(self):
        d = self.data
        self.assertEqual(d['sources'], fit.sources())
        self.assertEqual(d['seed'], fit.pilot.SEED)
        self.assertEqual((d['eligible'], d['drawings']), (5428, 64))
        self.assertEqual(len(set(fit.pilot.indices(d['eligible']))), d['drawings'])
        self.assertEqual(d['drawings'], self.control['drawings'])
        self.assertEqual(d['standingFailures'], 0)
        self.assertEqual(d['changedLower'], self.control['changedLower'])
        self.assertEqual(d['changedLower'], 2)
        self.assertEqual(d['fixedMm'], fit.read(fit.boxes.OUTPUT)['planesMm']['middle'] + 10)
        self.assertEqual(d['fixedMm'], 155)
        self.assertEqual(d['adjustedMmCounts'], {
            '135': 1, '140': 2, '145': 6, '150': 7, '155': 8, '160': 8,
            '165': 9, '170': 13, '175': 6, '180': 3, '195': 1})
        self.assertEqual(sum(d['adjustedMmCounts'].values()), d['drawings'])
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])

    def test_archived_direct_join(self):
        self.assertTrue(self.data['archivedDirectMatched'])
        for key in ('step', 'turn'):
            for grid in ('28', '56'):
                prior = self.control[key]['all'][grid]
                self.assertEqual(self.data[key]['existing'][grid],
                                 dict(checked=prior['n'], **prior['direct']))

    def test_paired_counts(self):
        # Poses repeat within a drawing. A drawing can contribute to several groups.
        for key, n, before, body, baseline, shared, drawings, combined_drawings in (
                ('upright', 64, 17, 1, 9, 4, 17, 22),
                ('step', 64, 8, 1, 1, 0, 8, 9),
                ('turn', 1600, 468, 25, 170, 69, 26, 58),
                ('all', 1728, 493, 27, 180, 73, 26, 58)):
            with self.subTest(group=key):
                g = self.data[key]
                self.assertEqual((g['samples'], g['paired'], g['unknown']), (n, n, 0))
                self.assertEqual(g['failedByStage'], {})
                self.assertEqual(g['existing']['either'], baseline)
                self.assertEqual((g['removed'], g['added'], g['retained']), (before, 0, 0))
                fixed, adjusted = g['fixed'], g['adjusted']
                for grid in ('28', '56'):
                    f = fixed[grid]
                    self.assertEqual((f['any'], f['body'], f['harness']), (before, body, before))
                    self.assertEqual(adjusted[grid], dict(any=0, drawings=0, body=0, harness=0,
                                                          bodyPairs={}, harnessPairs={}))
                self.assertEqual((fixed['either'], fixed['both'], fixed['drawings']),
                                 (before, before, drawings))
                self.assertEqual((fixed['alsoExisting'], fixed['equipmentOnly']), (shared, before-shared))
                self.assertEqual((fixed['combined'], fixed['combinedDrawings']),
                                 (baseline+before-shared, combined_drawings))
                self.assertEqual((adjusted['either'], adjusted['both'], adjusted['drawings']), (0, 0, 0))
                self.assertEqual((adjusted['combined'], adjusted['combinedDrawings']),
                                 (baseline, g['existing']['drawings']))
        self.assertEqual(self.data['all']['adjusted']['combinedDrawings'], 57)

    def test_pair_tallies_add_across_poses(self):
        for grid in ('28', '56'):
            for field in ('bodyPairs', 'harnessPairs'):
                total = Counter()
                for group in ('upright', 'step', 'turn'):
                    total.update(self.data[group]['fixed'][grid][field])
                self.assertEqual(dict(total), self.data['all']['fixed'][grid][field])
        # The same number of flagged scenes can have different pairs of parts.
        for grid, count in [('28', 284), ('56', 294)]:
            self.assertEqual(self.data['all']['fixed'][grid]['harnessPairs']['0 / Waist'], count)


def scene(existing=False, fixed=False, adjusted=False):
    flags = dict.fromkeys(fit.chest.FIELDS, False)
    flags.update(any=existing, body=existing)
    return dict(baseline=flags,
                fixed=dict(body=[[0, 'Trunk']] if fixed else [], harness=[]),
                adjusted=dict(body=[], harness=[[1, 'Waist']] if adjusted else []))


class PairingRules(unittest.TestCase):
    def test_unknown_on_either_mesh_removes_whole_pair(self):
        rows = [{'failed': 'standing'},
                {'28': [scene(True, True, True), {'failed': 'scene'}],
                 '56': [{'failed': 'equipment'}, scene(True, True, True)]},
                {'28': [scene(), scene()], '56': [scene(), scene()]}]
        g = fit.section(rows, [0, 1])
        self.assertEqual((g['samples'], g['unknown'], g['paired']), (6, 4, 2))
        self.assertEqual(g['failedByStage'], {'28/standing': 2, '56/standing': 2,
                                               '28/scene': 1, '56/equipment': 1})
        for grid in ('28', '56'):
            self.assertEqual(g['existing'][grid]['checked'], 3)
            self.assertEqual(g['existing'][grid]['any'], 1)
        self.assertEqual(g['existing']['either'], 0)
        for depth in ('fixed', 'adjusted'):
            self.assertEqual(g[depth]['combined'], 0)
        self.assertEqual(fit.section(rows[:1], [0])['paired'], 0)

    def test_different_mesh_hits_and_overlapping_baseline(self):
        rows = [{'28': [scene(fixed=True), scene(), scene(True, True)],
                 '56': [scene(existing=True), scene(adjusted=True), scene(False, True, True)]}]
        g = fit.section(rows, range(3))
        self.assertEqual((g['removed'], g['added'], g['retained']), (1, 1, 1))
        self.assertEqual((g['fixed']['both'], g['adjusted']['both']), (1, 0))
        self.assertEqual((g['fixed']['alsoExisting'], g['adjusted']['equipmentOnly']), (2, 1))
        self.assertEqual((g['adjusted']['combined'], g['adjusted']['combinedDrawings']), (3, 1))
        bad = {'all': {n: {'direct': {}} for n in fit.chest.GRIDS}}
        with self.assertRaisesRegex(ValueError, 'Changed chest-turn flags'):
            fit.section(rows, range(3), bad)
