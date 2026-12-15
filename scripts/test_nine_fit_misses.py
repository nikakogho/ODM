"""Offline checks of the harness conflict counts across both standing-choice groups."""
import unittest

from scripts import nine_fit_misses as study


VIEWS = ('28', '56', 'either', 'both')
SECTIONS = ('pairs', 'groups', 'poses')


class Attribution(unittest.TestCase):
    def test_same_scene_and_different_poses(self):
        events = {(0, 0, 'Waist / L forearm'), (0, 0, 'Waist / R forearm'),
                  (0, 8, 'Waist / R forearm'), (1, 8, 'R hip / R thigh'),
                  (1, 26, 'Waist / L forearm'), (2, 8, 'L hip / L thumb'),
                  (2, 8, 'L hip / L hand'), (3, 26, 'R hip / R thigh')}
        r = study.summarize(events, 6)
        self.assertEqual((r['drawings'], r['scenes'], r['events']), (4, 6, 8))
        # Two different arm pairs in the same scene count as one affected
        # drawing for the group. A later hip conflict removes exclusivity.
        self.assertEqual(r['groups']['waistArm'], dict(drawings=2, scenes=3, only=1))
        self.assertEqual(r['groups']['hipArm'], dict(drawings=1, scenes=1, only=1))
        self.assertEqual(r['pairs']['Waist / R forearm'], dict(drawings=1, scenes=2, only=0))
        self.assertEqual(r['pairs']['R hip / R thigh'], dict(drawings=2, scenes=2, only=1))
        self.assertEqual(r['poses']['8'], dict(drawings=3, scenes=3, only=1))
        self.assertEqual(r['poses']['26'], dict(drawings=2, scenes=2, only=1))
        self.assertEqual(r['combinations'], {'waistArm':1, 'hipThigh+waistArm':1,
                                             'hipArm':1, 'hipThigh':1})

    def test_thigh_pairs_share_one_group(self):
        events = {(1, 4, 'L thigh band / R thigh band'), (1, 5, 'R thigh band / L thigh'),
                  (2, 0, 'Waist / L thigh'), (2, 0, 'Waist / Trunk'),
                  (3, 8, 'Chest / R arm')}
        r = study.summarize(events, 4)
        self.assertEqual(r['groups']['thighBand'], dict(drawings=1, scenes=2, only=1))
        self.assertEqual(r['combinations'], {'thighBand':1, 'waistThigh+waistTrunk':1, 'chestArm':1})

    def test_empty_and_unclassified(self):
        r = study.summarize(set(), 64)
        self.assertEqual((r['drawings'], r['scenes'], r['events']), (0, 0, 0))
        self.assertEqual(r['combinations'], {})
        for bad in [(0, 0, 'Unknown / R arm'), (64, 0, study.HIP), (1, 27, study.HIP)]:
            with self.assertRaises(ValueError):
                study.summarize({bad}, 64)

    def test_held_out_shapes_use_first_group_split(self):
        values = [dict(size=v) for v in [10]*32 + [20]*32 + [15, 16] + [100]*62]
        events = {(0, 26, study.HIP), (64, 26, study.HIP), (65, 9, 'L hip / L hand')}
        # First median 15. The second group alone would give 100.
        result = study.shapes(values, range(64, 128), events)['size']
        self.assertEqual(result['above'], dict(drawings=63, miss=1, hipThigh=0))
        self.assertEqual(result['rest'], dict(drawings=1, miss=1, hipThigh=1))


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_previous_masks(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertEqual(self.data['flagHash'], study.RAW)
        self.assertIsNone(self.data['physicalFit'])
        self.assertIsNone(self.data['loadedMotion'])
        choices = study.read('project/nine-row-choice.json')
        donning = study.read('project/nine-donning.json')
        for sample in ('original', 'next'):
            actual = self.data[sample]['either']
            old = choices[sample]['combined']['standing']
            self.assertEqual(actual['scenes'], old['harnessScenes'])
            self.assertEqual(actual['drawings'], old['harness'])
            self.assertEqual(actual['drawings'], donning[sample]['standing']['harness'])
            self.assertEqual(64-actual['drawings'], donning[sample]['standing']['geometryClear'])
        total = self.data['pooled']['either']
        self.assertEqual((total['drawings'], total['scenes']), (16, 40))

    def test_shape_subsets(self):
        for sample, n in [('original', 64), ('next', 64), ('pooled', 128)]:
            summary = self.data[sample]['either']
            shapes = self.data[sample]['shapes']
            self.assertCountEqual(shapes, ['stature', 'thigh', 'hipDepth', 'shoulderWidth', 'shoulderHeight'])
            for split in shapes.values():
                for k, expected in [('drawings', n), ('miss', summary['drawings']),
                                    ('hipThigh', summary['pairs'][study.HIP]['drawings'])]:
                    self.assertEqual(split['above'][k] + split['rest'][k], expected)

    def test_last_turn_hip_probe(self):
        table = self.data['hipProbe']
        self.assertEqual([r['grid'] for r in table], [28, 56, 112, 224])
        self.assertEqual([r['drawings'] for r in table], [3, 6, 7, 7])
        self.assertEqual([r['newToEither'] for r in table], [0, 0, 1, 1])
        last = 0
        for r in table:
            self.assertEqual(r['cells']['4,3'], r['drawings'])
            self.assertEqual(r['drawings'], r['original'] + r['next'])
            self.assertEqual(r['drawings'], last + r['addedSincePrevious'] - r['lostSincePrevious'])
            self.assertLessEqual(r['newToEither'], r['drawings'])
            for cell, count in r['cells'].items():
                i, j = map(int, cell.split(','))
                self.assertTrue(0 <= i < 8 and 0 <= j < 4)
                self.assertTrue(0 < count <= r['drawings'])
            if r['grid'] in (28, 56):
                self.assertEqual(r['newToEither'], 0)
                for sample in ('original', 'next'):
                    pair = self.data[sample][str(r['grid'])]['pairs'].get(study.HIP, {})
                    self.assertEqual(r[sample], pair.get('drawings', 0))
                    self.assertEqual(r[sample], pair.get('scenes', 0))
            last = r['drawings']

    def test_first_sample_by_label_and_pose(self):
        old = study.read('project/nine-bands-together.json')
        for view in VIEWS:
            actual = self.data['original'][view]
            ref = old['all']['all']['harness'][view]
            self.assertEqual(actual['drawings'], ref['drawings']['after'])
            self.assertEqual(actual['scenes'], ref['after'])
            if view != 'both':
                self.assertEqual({k:v['scenes'] for k,v in actual['pairs'].items() if v['scenes']},
                                 {k:v['after'] for k,v in ref['byName'].items() if v['after']})
            for name, indices in [('upright', [0]), ('step', [1]), ('turn', range(2, 27))]:
                count = sum(actual['poses'].get(str(i), {}).get('scenes', 0) for i in indices)
                self.assertEqual(count, old[name]['all']['harness'][view]['after'])

    def test_mesh_set_arithmetic(self):
        for sample in ('original', 'next', 'pooled'):
            coarse, fine, union, common = (self.data[sample][k] for k in VIEWS)
            # Only exact triples obey inclusion-exclusion. The same pose
            # can have two different pair labels on the two meshes.
            self.assertEqual(coarse['events']+fine['events'], union['events']+common['events'])
            for k in ('drawings', 'scenes'):
                self.assertLessEqual(common[k], min(coarse[k], fine[k]))
                self.assertGreaterEqual(union[k], max(coarse[k], fine[k]))
            for v in (coarse, fine, union, common):
                self.assertEqual(v['events'], sum(p['scenes'] for p in v['pairs'].values()))
                self.assertEqual(v['scenes'], sum(p['scenes'] for p in v['poses'].values()))
                self.assertEqual(v['drawings'], sum(v['combinations'].values()))
                for group, stats in v['groups'].items():
                    self.assertEqual(stats['only'], v['combinations'].get(group, 0))
                    self.assertEqual(stats['drawings'], sum(n for k, n in v['combinations'].items()
                                                            if group in k.split('+')))
                for section in SECTIONS:
                    self.assertLessEqual(sum(w['only'] for w in v[section].values()), v['drawings'])

    def test_pooled_adds_disjoint_drawings(self):
        for view in VIEWS:
            a, b, total = (self.data[k][view] for k in ('original', 'next', 'pooled'))
            for key in ('drawings', 'scenes', 'events'):
                self.assertEqual(total[key], a[key]+b[key])
            for section in SECTIONS:
                for key in a[section].keys() | b[section].keys():
                    for count in ('drawings', 'scenes', 'only'):
                        self.assertEqual(total[section][key][count],
                                         sum(r[section].get(key, {}).get(count, 0) for r in (a, b)))


if __name__ == '__main__':
    unittest.main()
