"""Audit the paired harness and gear comparison without replaying the survey."""
from collections import Counter
import unittest

from scripts import nine_depth_lower as study


class DepthLower(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.fit = study.read(study.fit.OUTPUT)
        cls.band = study.read(study.band.OUTPUT)

    def test_sample_and_controls(self):
        d = self.data
        self.assertEqual(d['sources'], study.sources())
        self.assertTrue(d['bandTurnMatched'] and d['depthFitMatched'])
        self.assertEqual((d['eligible'], d['seed']), (5428, study.pilot.SEED))
        self.assertEqual((d['eligible'], d['seed']), (self.fit['eligible'], self.fit['seed']))
        self.assertEqual((d['drawings'], d['alreadyLower']), (64, 2))
        self.assertEqual(d['drawings'], self.band['drawings'])
        self.assertEqual(d['alreadyLower'], self.band['alreadyLower'])
        self.assertEqual(d['alreadyLower'], self.fit['changedLower'])
        self.assertEqual(self.fit['all']['unknown'], 0)
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])

    def test_earlier_faults(self):
        for name, source, n, apart, drawings in (('upright','standing',64,57,57), ('step','step',64,59,59),
                                                 ('turn','turn',1600,1428,62), ('all','sequence',1728,1544,62)):
            for group, size in (('all',n), ('apart',apart)):
                item = self.data[name][group]
                self.assertEqual(item['n'], size)
                self.assertEqual(item['drawings'], 64 if group=='all' else drawings)
                for mesh in ('either','both'):
                    self.assertEqual(item['harness'][mesh], self.band[source][group][mesh])
                    combined = item['combined'][mesh]
                    if group == 'all':
                        old = self.fit[name]['adjusted']
                        self.assertEqual(item['equipment'][mesh]['rule'], old[mesh])
                        if mesh == 'either':
                            self.assertEqual(combined['rule'], old['combined'])
                            self.assertEqual(combined['drawings']['rule'], old['combinedDrawings'])
        turn = self.data['turn']['apart']['harness']['both']
        self.assertEqual((turn['rule'],turn['lower'],turn['removed'],turn['added']), (90,47,43,0))
        self.assertEqual(turn['drawings'], dict(rule=49,lower=19,removed=30,added=0))
        self.assertEqual(self.data['harnessExceptionRecheck'], self.band['recheck'])
        for grid, row in self.data['harnessExceptionRecheck'].items():
            self.assertEqual((row['n'],row['overlap']), (1,0))
            self.assertEqual(row['newPair'], int(grid != '28'))
            if grid != '28':
                self.assertEqual(row['byName']['R hip / R thigh']['added'], 1)

    def test_persistent_and_new_issues(self):
        for group, old, lower, added, pelvis in (('all',180,88,4,49), ('apart',98,55,1,39)):
            part = self.data['all'][group]
            self.assertEqual(part['drawings'], 64 if group == 'all' else 62)
            for grid in ('28','56'):
                gear = part['equipment'][grid]
                self.assertEqual(gear['any'], dict(rule=0,lower=0,removed=0,added=0))
                self.assertEqual(gear['byName'], {})
            combined = part['combined']
            for mesh in ('either','both'):
                self.assertEqual(combined[mesh], part['harness'][mesh])
            counts = combined['either']
            self.assertEqual((counts['rule'],counts['lower'],counts['added']), (old,lower,0))
            self.assertEqual((combined['newPair'],combined['newOnFlagged']), (added,added))
            self.assertEqual(combined['addedPairs'], {'R hip / R thigh':added})
            self.assertEqual(combined['removedPairs']['R thigh band / Pelvis'], pelvis)
            self.assertEqual(self.data['turn'][group]['combined']['addedPairs'], combined['addedPairs'])

    def test_paired_changes(self):
        for group in ('all','apart'):
            for kind in ('harness','equipment','combined'):
                total = self.data['all'][group][kind]
                parts = [self.data[name][group][kind] for name in ('upright','step','turn')]
                for mesh in ('either','both'):
                    for key in ('rule','lower','added','removed'):
                        self.assertEqual(total[mesh][key], sum(p[mesh][key] for p in parts))
                    for p in [*parts,total]:
                        for counts in (p[mesh],p[mesh]['drawings']):
                            self.assertEqual(counts['rule']-counts['removed'],
                                             counts['lower']-counts['added'])
                if kind == 'harness':
                    continue
                for k in ('newPair','lostPair','newOnFlagged'):
                    self.assertEqual(total[k], sum(p[k] for p in parts))
                for k in ('addedPairs','removedPairs'):
                    names = Counter()
                    for p in parts:
                        names.update(p[k])
                    self.assertEqual(dict(names), total[k])
                for p in [*parts,total]:
                    self.assertEqual(p['newPair'], p['newOnFlagged'] + p['either']['added'])
                    self.assertGreaterEqual(p['lostPair'], p['either']['removed'])


class PairIdentity(unittest.TestCase):
    def test_changed_pair_in_already_flagged_scene(self):
        # One existing issue changes identity. Another pose newly hits two
        # boxes. A third changes on one mesh where the mannequin thighs overlap.
        def scene(before=(), after=(), boxes=(), overlap=False):
            return dict(rule=dict(hits=list(before)), lower=dict(hits=list(after)),
                        adjusted=dict(harness=[], body=[]), thighs=overlap,
                        lowerAdjusted=dict(harness=[[i,'Waist'] for i in boxes],body=[]))
        row = {'28': [scene(['A'],['B']),scene(boxes=[1,2]),scene(boxes=[1],overlap=True)],
               '56': [scene(['A'],['B']),scene(boxes=[1]),scene()]}
        apart = study.compare([row], range(3), True)
        self.assertEqual((apart['n'],apart['drawings']), (2,1))
        both = apart['combined']
        self.assertEqual(both['either'], dict(rule=1,lower=2,added=1,removed=0,
                                                drawings=dict(rule=1,lower=1,added=0,removed=0)))
        self.assertEqual((both['newPair'],both['newOnFlagged'],both['lostPair']), (2,1,1))
        self.assertEqual(both['addedPairs'], {'B':1,'Box 1 / harness / Waist':1,'Box 2 / harness / Waist':1})
        self.assertEqual(both['removedPairs'], {'A':1})
        all_rows = study.compare([row], range(3), False)['equipment']
        self.assertEqual((all_rows['either']['added'],all_rows['both']['added']), (2,1))
