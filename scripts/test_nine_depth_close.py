"""Offline checks for the three standing offsets on the paired survey sample."""
from collections import Counter
import unittest

from scripts import nine_depth_close as close, nine_depth_lower as prior


OFFSETS = ('0', '5', '10')
POSES = ('upright', 'step', 'turn')
METHODS = ('rule', 'lower')


class DepthClose(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = prior.read(close.OUTPUT)
        cls.control = prior.read(prior.OUTPUT)

    def test_sample_and_control(self):
        d = self.data
        self.assertEqual(d['sources'], close.sources())
        self.assertTrue(d['lowerMatched'])
        self.assertEqual(d['offsetsMm'], [0, 5, 10])
        self.assertEqual((d['eligible'], d['drawings'], d['alreadyLower']), (5428, 64, 2))
        for k in ('eligible', 'drawings', 'alreadyLower', 'seed', 'harnessExceptionRecheck'):
            self.assertEqual(d[k], self.control[k])
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])
        for group, size, apart, drawings in (
                ('upright', 64, 57, 57), ('step', 64, 59, 59),
                ('turn', 64*25, 1428, 62), ('all', 64*27, 1544, 62)):
            for subset, expected in (('all', (size, 64)), ('apart', (apart, drawings))):
                rows = d[group][subset]
                self.assertCountEqual(rows, (*OFFSETS, 'changes'))
                old = self.control[group][subset]
                self.assertEqual({k:v for k,v in rows['10'].items() if k!='pairs'}, old)
                for offset in OFFSETS:
                    row = rows[offset]
                    self.assertEqual((row['n'], row['drawings']), expected)
                    self.assertEqual(row['harness'], old['harness'])

    def test_mesh_union_and_intersection(self):
        for group in (*POSES, 'all'):
            for subset in ('all', 'apart'):
                for offset in OFFSETS:
                    part = self.data[group][subset][offset]
                    gear = part['equipment']
                    for method in METHODS:
                        with self.subTest(group=group, subset=subset, offset=offset, method=method):
                            n28, n56 = (gear[g]['any'][method] for g in ('28', '56'))
                            either, both = (gear[k][method] for k in ('either', 'both'))
                            self.assertEqual(n28+n56, either+both)
                            self.assertLessEqual(both, min(n28, n56))
                            self.assertLessEqual(either, part['n'])
                            pairs = part['pairs'][method]
                            # A common scene can have different box contacts on each mesh.
                            counts = Counter()
                            for grid in ('28', '56'):
                                counts.update({name:v[method] for name,v in gear[grid]['byName'].items()
                                               if v[method]})
                            self.assertEqual(counts, Counter(pairs['either']) + Counter(pairs['both']))
                            self.assertGreaterEqual(sum(pairs['either'].values()), either)
                            for name, hits in pairs['both'].items():
                                self.assertLessEqual(hits, min(both, pairs['either'][name]))
                            combined = part['combined']['either'][method]
                            harness = part['harness']['either'][method]
                            self.assertLessEqual(max(either, harness), combined)
                            self.assertLessEqual(combined, min(part['n'], either+harness))

    def test_pose_partitions(self):
        for subset in ('all', 'apart'):
            for offset in OFFSETS:
                full = self.data['all'][subset][offset]
                parts = [self.data[g][subset][offset] for g in POSES]
                for mesh in ('either', 'both'):
                    for kind in ('equipment', 'combined'):
                        total = full[kind][mesh]
                        for key in (*METHODS, 'added', 'removed'):
                            self.assertEqual(total[key], sum(r[kind][mesh][key] for r in parts))
                        for counts in (total, total['drawings']):
                            self.assertEqual(counts['rule'] - counts['removed'],
                                             counts['lower'] - counts['added'])
                    for method in METHODS:
                        tally = Counter()
                        for row in parts:
                            tally.update(row['pairs'][method][mesh])
                        self.assertEqual(dict(tally), full['pairs'][method][mesh])

    def test_equipment_hits_only_in_turns(self):
        for subset, cases in (
                ('all', ((164, 38), (5, 5), (0, 0))),
                ('apart', ((145, 32), (4, 4), (0, 0)))):
            for offset, (hits, drawings) in zip(OFFSETS, cases, strict=True):
                for name in ('upright', 'step', 'turn', 'all'):
                    row = self.data[name][subset][offset]
                    expected = (hits, drawings) if name in ('turn','all') else (0, 0)
                    gear = row['equipment']
                    for grid in ('28', '56'):
                        self.assertEqual(gear[grid]['any'], dict(rule=expected[0], lower=expected[0],
                                                                added=0, removed=0))
                    for method in METHODS:
                        for mesh in ('either', 'both'):
                            self.assertEqual((gear[mesh][method], gear[mesh]['drawings'][method]), expected)
                            observed = row['pairs'][method][mesh]
                            self.assertTrue(all(' / harness / ' in label for label in observed))
                            if offset == '5' and expected[0]:
                                self.assertEqual(observed, {'Box 1 / harness / Waist': expected[0]})
        for offset, hits, drawings in (('0', 241, 48), ('5', 92, 28), ('10', 88, 27)):
            combined = self.data['all']['all'][offset]['combined']['either']
            self.assertEqual((combined['lower'], combined['drawings']['lower']), (hits, drawings))

    def test_paired_changes(self):
        for subset in ('all', 'apart'):
            for a, b in (('0','5'), ('5','10'), ('0','10')):
                for method in METHODS:
                    for name in (*POSES, 'all'):
                        g = self.data[name][subset]
                        changes = g['changes'][method][a+'to'+b]
                        before, after = (g[k]['equipment']['either'] for k in (a, b))
                        self.assertEqual(before[method] - changes['cleared'],
                                         after[method] - changes['added'])
                        self.assertEqual(before['drawings'][method] - changes['clearedDrawings'],
                                         after['drawings'][method] - changes['addedDrawings'])
                        self.assertGreaterEqual(changes['lostPair'], changes['cleared'])
                        self.assertGreaterEqual(changes['newPair'], changes['added'])


class MeshControls(unittest.TestCase):
    def test_different_pair_and_changed_flagged_scene(self):
        # One drawing with different box hits on each mesh, then a second
        # scene with the same hit on both meshes and thighs crossed on one.
        def scene(i, overlap=False):
            def gear(box):
                return dict(rule=dict(body=[[box, 'Trunk']] if box is not None else [], harness=[]),
                            lower=dict(body=[], harness=[]))
            return dict(thighs=overlap, rule=dict(hits=[]), lower=dict(hits=[]),
                        gear={'0':gear(i), '5':gear(2 if i<2 else None), '10':gear(None)})
        rows = [{'28':[scene(0), scene(3, True)], '56':[scene(1), scene(3)]}]
        full = close.compare(rows, range(2), False, 0)
        self.assertEqual(full['equipment']['both']['rule'], 2)
        self.assertEqual(full['pairs']['rule']['both'], {'Box 3 / body / Trunk':1})
        apart = close.compare(rows, range(2), True, 0)
        self.assertEqual(apart['n'], 1)
        self.assertEqual(apart['pairs']['rule']['both'], {})
        self.assertEqual(apart['pairs']['rule']['either'],
                         {'Box 0 / body / Trunk':1, 'Box 1 / body / Trunk':1})
        changes = close.changes(rows, range(2), False)['rule']['0to5']
        self.assertEqual(changes, dict(cleared=1, added=0, clearedDrawings=0, addedDrawings=0,
                                       lostPair=2, newPair=1))
