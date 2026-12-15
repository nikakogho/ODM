"""Offline checks of fixed-placement standing across both turn directions."""
from itertools import product
import unittest
from unittest.mock import patch

from scripts import nine_turn_joint as study


COHORTS = ('original','next')
VARIANTS = ('baseline','right','paired')
GROUPS = ('old','right','all')
PACKS = ('nominal','allowance','both')
COUNTS = ('allClear','forward','rearward')


class Synthetic(unittest.TestCase):
    def test_same_count_different_drawings(self):
        # Drawing 0 fails gear and harness. Drawing 64 is outside this
        # cohort. Of the two recoveries only 1 clears both packs. The other
        # (4) still fails one standing test. Drawing 2 is newly blocked.
        before = {0,1,4,64}
        after = {0,2,64}
        masks = {}
        for group in ('control',*GROUPS):
            for variant in VARIANTS:
                harness = before if variant=='baseline' else after
                if group=='right':
                    harness = set()
                masks[group,variant] = ({0},harness)
        limits = {}
        for edge in ('base','forward','rearward'):
            a,b = [60.]*7,[60.]*7
            a[4],b[5],b[6] = 70.,75.,None
            if edge=='forward':
                a[1] = 62.
            if edge=='rearward':
                a[4] = 60.
            limits['nominal',edge],limits['allowance',edge] = a,b
            limits['both',edge] = [None if y is None else max(x,y) for x,y in zip(a,b)]
        rows = {(r['group'],r['variant']):r for r in
                study.intersect(masks,limits,'original',set(range(7)))}
        old = rows['all','baseline']
        new = rows['all','right']
        self.assertEqual((old['gear'],old['harness'],old['overlap'],old['geometryClear']),
                         (1,3,1,4))
        self.assertEqual(new['geometryClear'],5)
        self.assertEqual(old['cases']['both']['allClear'],2)
        self.assertEqual(new['cases']['both'],dict(allClear=2,forward=1,rearward=3,
                         lostAt60=3,gained=1,lost=1,minimumKg=None))
        self.assertEqual(new['cases']['nominal']['minimumKg'],70.)
        self.assertEqual(new['cases']['allowance']['gained'],2)
        self.assertEqual(rows['right','right']['cases']['both']['gained'],0)

    def test_empty_intersection_has_no_threshold(self):
        masks = {(g,v):({0},{1}) for g in ('control',*GROUPS) for v in VARIANTS}
        rows = study.intersect(masks,{},'original',{0,1})
        for r in rows:
            self.assertEqual(r['geometryClear'],0)
            for item in r['cases'].values():
                self.assertIsNone(item['minimumKg'])
                self.assertEqual(item['allClear'],0)

    def test_equal_counts_cannot_substitute_for_same_drawings(self):
        masks = {(g,v):(set(),{0}) for g in GROUPS for v in VARIANTS}
        masks['all','paired'] = (set(),{1})
        with patch.object(study,'sources',return_value={}), \
             patch.object(study.pair,'masks',return_value=([None]*128,masks)):
            with self.assertRaisesRegex(ValueError,'Unmatched turn comparison'):
                study.report(None)


class TurnJoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = {(r['cohort'],r['group'],r['variant']):r for r in cls.data['rows']}

    def test_coverage(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['drawings'],128)
        self.assertEqual(self.data['wearerKg'],[60,120])
        self.assertEqual(self.data['stepMm'],10)
        for key in ('physicalFit','loadedMotion','addedMass'):
            self.assertIsNone(self.data[key])
        expected = [*product(COHORTS,GROUPS,VARIANTS),
                    *product(COHORTS,('control',),VARIANTS[:2])]
        self.assertCountEqual(self.rows.keys(),expected)
        self.assertEqual(len(self.data['rows']),len(expected))

    def test_original_right_only_refinement(self):
        prior = study.read('project/nine-hip-joint.json')
        archive = {(r['group'],r['variant']):r for r in prior['rows']}
        for cohort in COHORTS:
            for v,previous in (('baseline','refined'),('right','bow')):
                row = self.rows[cohort,'control',v]
                for k in ('harness','gear','geometryClear','cases'):
                    self.assertEqual(row[k],archive[cohort,previous][k])
                # The new 'old' group adds fine left-hip checks to the
                # previous poses. It cannot restore a previously lost body.
                fine = self.rows[cohort,'old',v]
                self.assertEqual(fine['gear'],row['gear'])
                self.assertGreaterEqual(fine['harness'],row['harness'])
                removed = row['geometryClear']-fine['geometryClear']
                for pack,key in product(PACKS,COUNTS):
                    delta = row['cases'][pack][key]-fine['cases'][pack][key]
                    self.assertTrue(0<=delta<=removed)

    def test_turn_union_before_counting(self):
        for cohort,variant in product(COHORTS,VARIANTS):
            left,right,all_poses = (self.rows[cohort,g,variant] for g in GROUPS)
            for k in ('gear','harness','overlap'):
                self.assertGreaterEqual(all_poses[k],max(left[k],right[k]))
            for k in ('gear','harness'):
                self.assertLessEqual(all_poses[k],left[k]+right[k])
            n = all_poses['geometryClear']
            self.assertGreaterEqual(n,left['geometryClear']+right['geometryClear']-64)
            for pack in PACKS:
                joint = all_poses['cases'][pack]
                for side in (left,right):
                    # Every passing body lost when the other poses are added
                    # must also have been removed from the geometry screen.
                    removed = side['geometryClear']-n
                    for k in COUNTS:
                        self.assertTrue(0<=side['cases'][pack][k]-joint[k]<=removed)
                    if n and side['cases'][pack]['minimumKg'] is not None:
                        self.assertLessEqual(joint['minimumKg'],side['cases'][pack]['minimumKg'])
                for k in ('gained','lost'):
                    self.assertLessEqual(joint[k],sum(s['cases'][pack][k] for s in (left,right)))

    def test_standing_intersection_and_gains(self):
        paired = study.read('project/nine-turn-pair.json')['rows']
        meshes = {(r['sample'],r['group'],r['variant']):r for r in paired}
        for (cohort,group,variant),row in self.rows.items():
            base = self.rows[cohort,group,'baseline']
            geometry = meshes[cohort,group,variant]
            for field in ('gear','harness','geometryClear'):
                self.assertEqual(row[field],geometry[field])
            n = row['geometryClear']
            self.assertEqual(n,64-row['gear']-row['harness']+row['overlap'])
            self.assertTrue(0<=row['overlap']<=min(row['gear'],row['harness']))
            self.assertEqual(set(row['cases']),set(PACKS))
            for p,case in row['cases'].items():
                ref = base['cases'][p]['allClear']
                passed = case['allClear']
                gain,loss = case['gained'],case['lost']
                self.assertEqual(passed,ref+gain-loss)
                self.assertTrue(0<=gain<=min(passed,geometry['gained']))
                self.assertTrue(0<=loss<=min(ref,geometry['lost']))
                if variant=='baseline':
                    self.assertEqual((gain,loss),(0,0))
                self.assertTrue(0<=case['forward']<=passed<=case['rearward']<=n)
                self.assertEqual(case['lostAt60'],n-passed)
                threshold = case['minimumKg']
                self.assertEqual(threshold==60,n>0 and passed==n)
                if threshold is not None:
                    self.assertTrue(60<=threshold<=120)
                    self.assertAlmostEqual(threshold*10,round(threshold*10))
            a,b,joint = (row['cases'][p] for p in PACKS)
            for k in COUNTS:
                self.assertTrue(max(0,a[k]+b[k]-n)<=joint[k]<=min(a[k],b[k]))
            for k in ('gained','lost'):
                self.assertLessEqual(joint[k],min(a[k],b[k]))
            limits = [a['minimumKg'],b['minimumKg']]
            self.assertEqual(joint['minimumKg'],None if None in limits else max(limits))


if __name__=='__main__':
    unittest.main()
