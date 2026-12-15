"""Offline tests for drawing-level recovery from arm conflicts in either turn."""
import unittest
from unittest.mock import patch

from scripts import nine_turn_arm as study


class Recovered(unittest.TestCase):
    def test_repeated_labels_other_poses_and_standing(self):
        a = (0, 2, 'Waist / L forearm')
        b = (0, 41, 'Waist / L forearm')
        c = (0, 41, 'R hip / R forearm')
        gear = {1}
        standing = {0, 1, 3, 4, 5}
        chest = {(i, 26, 'Chest / R arm') for i in [1, 2, 3, 4]}
        events = {a,b,c,(4, 26, 'R hip / R thigh')} | chest
        got = study.recovered(gear, events, standing, chest | {a,b})
        # Drawing 0 still has a hip conflict. 1 fails gear, 2 fails standing,
        # 4 has a non-arm conflict, and 5 was already clear.
        self.assertEqual(got, {3})
        self.assertEqual(study.recovered(gear, events, standing, chest | {a,b,c}), {0, 3})
        self.assertEqual(study.recovered(gear, events, standing, {a,c}), set())
        self.assertEqual(study.recovered(gear, events, standing, set()), set())
        with self.assertRaises(ValueError):
            study.recovered(gear, events, standing, {(7, 2, 'Chest / R arm')})

    def test_all_faces_in_both_meshes_must_be_free(self):
        first, second, third = [(i, 1, 'Chest / R arm') for i in range(3)]
        face = dict(strip=1, sideDeg=30, pinned=False, near=False)
        hits = {first:{'28':[face], '56':[dict(face, pinned=True)]},
                second:{'56':[face, dict(face, near=True)]},
                third:{'28':[face], '56':[dict(face, sideDeg=31)]}}
        controls = [dict(group='all', variant='right', cases={'both':dict(allClear=0)})]*2
        with patch.object(study, 'read', return_value=dict(rows=controls)):
            data = study.summary('all', {('all','right'):(set(),set(hits))}, {0,1,2}, hits)
        chest = data['options']['Chest']
        self.assertEqual((chest['pinnedEvents'], chest['bothMeshes']), (1, 2))
        self.assertEqual((chest['any']['gain'], chest['free']['gain'], chest['outer30']['gain']),
                         (3, 1, 0))

    def test_recovery_is_not_additive(self):
        first = {(0, 26, 'Chest / R arm'), (1, 12, 'Chest / L arm')}
        second = {(0, 27, 'R hip / R forearm'), (2, 30, 'R hip / R forearm')}
        def gained(removed):
            return study.recovered(set(), first|second, {0,1,2}, removed)
        self.assertEqual(gained(first), {1})
        self.assertEqual(gained(second), {2})
        self.assertEqual(gained(first|second), {0,1,2})


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.joint = study.read('project/nine-turn-joint.json')
        cls.pair = study.read('project/nine-turn-pair.json')

    def test_before_is_the_joint_right_panel_screen(self):
        self.assertEqual(self.report['sources'], study.sources())
        for k in ('physicalFit','loadedMotion','changedGeometry'):
            self.assertIsNone(self.report[k])
        for group in ('old', 'right', 'all'):
            cases = [r for r in self.joint['rows'] if r['group'] == group and r['variant'] == 'right']
            self.assertCountEqual([r['cohort'] for r in cases], ['original', 'next'])
            expected = sum(r['cases']['both']['allClear'] for r in cases)
            self.assertEqual(self.report[group]['before'], expected)

    def test_arm_counts_across_poses(self):
        # Count the unique (drawing, pose, label) triples in the frozen
        # right-panel comparison. Different poses can flag the same drawing.
        for group, expected in [('old',(27,8,7,4)), ('right',(19,4,0,4)), ('all',(46,8,7,5))]:
            data = self.report[group]
            self.assertEqual((data['armEvents'], data['armDrawings'],
                              data['leftDrawings'], data['rightDrawings']), expected)
            row, = [r for r in self.pair['rows']
                    if (r['group'], r['variant'], r['sample']) == (group, 'right', 'pooled')]
            self.assertLessEqual(data['armEvents'], row['harnessEvents'])
            self.assertLessEqual(data['armDrawings'], row['harness'])
        self.assertEqual(self.report['all']['armEvents'],
                         self.report['old']['armEvents']+self.report['right']['armEvents'])

    def test_removal_scope_and_shared_drawings(self):
        # Independent (events, drawings) tallies from the two raw mesh runs.
        expected = {
            'old':[(7,3), (10,5), (10,4)],
            'right':[(8,2), (9,2), (2,1)],
            'all':[(15,3), (19,5), (12,4)],
        }
        zones = ('Chest','Waist','Hip')
        for group, counts in expected.items():
            row = self.report[group]
            options = row['options']
            for area, pair in zip(zones, counts, strict=True):
                result = options[area]['any']
                self.assertEqual((result['events'], result['drawings']), pair)
            self.assertEqual(options['All']['any']['events'], row['armEvents'])
            self.assertEqual(options['All']['any']['drawings'], row['armDrawings'])
            for area in (*zones, 'All'):
                info = options[area]
                strict, loose = info['free'], info['any']
                self.assertEqual(sum(info['meshEvents'].values())-info['bothMeshes'], loose['events'])
                self.assertLessEqual(info['pinnedEvents'] + strict['events'], loose['events'])
                self.assertEqual(strict['events'], info['left']['events'] + info['right']['events'])
                self.assertGreaterEqual(strict['gain'], info['left']['gain'] + info['right']['gain'])
                if area == 'Chest':
                    self.assertLessEqual(info['outer30']['gain'], strict['gain'])
                for key in ('events','drawings','gain','originalGain','nextGain'):
                    self.assertTrue(0 <= strict[key] <= loose[key])
                for option in (strict, loose):
                    self.assertLessEqual(option['gain'], option['drawings'])
                    self.assertLessEqual(option['drawings'], option['events'])
                    self.assertEqual(option['gain'], option['originalGain']+option['nextGain'])
                    self.assertEqual(option['after'], row['before']+option['gain'])
            for scope in ('free','any'):
                total = options['All'][scope]
                self.assertEqual(total['events'], sum(options[z][scope]['events'] for z in zones))
                # A drawing can clear by removing only one area's conflicts
                # or require multiple areas. It never counts twice as a gain.
                self.assertGreaterEqual(total['gain'], sum(options[z][scope]['gain'] for z in zones))
        bound = self.report['all']['options']['All']['any']
        self.assertLessEqual(bound['originalGain'], 2)
        self.assertLessEqual(bound['nextGain'], 3)


if __name__ == '__main__':
    unittest.main()
