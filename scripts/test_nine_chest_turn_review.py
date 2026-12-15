"""Independent review of the fixed right hip, chest and two-load standing counts."""
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
TURN = ROOT/'tmp/turn-531'
CHEST = ROOT/'tmp/chest-539'
GROUPS = {'old': range(27), 'right': range(27, 51), 'all': range(51)}
COHORTS = {'original': range(64), 'next': range(64, 128), 'pooled': range(128)}
VARIANTS = ('before', 'after')
COUNTS = ('gear', 'harness', 'geometryClear', 'allClear', 'gained', 'lost')


def archive(name):
    return json.loads((ROOT/'project'/('nine-'+name+'.json')).read_bytes())


def event_drawings(events, group, sample):
    return {i for i, j, label in events if j in GROUPS[group] and i in COHORTS[sample]}


class ChestReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = archive('chest-turn')
        cls.rows = {(r['group'], r['variant'], r['sample']): r for r in cls.data['rows'] or []}
        cls.old = {(r['group'], r['cohort']): r for r in archive('turn-joint')['rows']
                   if r['variant'] == 'right'}
        cls.arm = archive('turn-arm')

    def test_aggregate_only(self):
        # Only source hashes, public aggregate diagnostics and the count table.
        self.assertEqual(set(self.data), {'sources','rawHash','complete','stop','drawings','tested',
            'pilot','poses','shift','joins','minCos','maxEdge','maxAreaChange','harness','gear',
            'byMesh','rows','physicalFit','materialResponse','loadedMotion'})
        for path,digest in self.data['sources'].items():
            self.assertNotIn('..',Path(path).parts)
            self.assertFalse(Path(path).is_absolute())
            self.assertRegex(digest,r'^[0-9a-f]{64}$')
        self.assertEqual(set(self.data['byMesh']),set(GROUPS))
        for group in GROUPS:
            self.assertEqual(set(self.data['byMesh'][group]),{'28','56'})
        summaries = [self.data[name] for name in ('harness','gear')]
        summaries.extend(v for group in self.data['byMesh'].values() for v in group.values())
        for s in summaries:
            self.assertEqual(set(s),{'before','after','added','removed','priorLabels','newLabels'})
            for key in ('priorLabels','newLabels'):
                for label,value in s[key].items():
                    self.assertIn('Chest',label)
                    self.assertIs(type(value),int)
        for key in ('physicalFit','materialResponse','loadedMotion'):
            self.assertIsNone(self.data[key])
        self.assertEqual(self.data['drawings'], 128)
        self.assertIn(self.data['tested'], range(1,129))
        if not self.data['complete']:
            self.assertIsNone(self.data['rows'])
            return
        self.assertEqual(self.data['tested'], 128)
        self.assertEqual(len(self.data['rows']), 18)
        self.assertEqual(set(self.rows), set(product(GROUPS, VARIANTS, COHORTS)))
        for r in self.rows.values():
            self.assertEqual(set(r), {'group','variant','sample',*COUNTS})
            for k in COUNTS:
                self.assertIs(type(r[k]), int)
                self.assertGreaterEqual(r[k], 0)

    def test_unchanged_right_hip_and_stance_controls(self):
        if not self.data['complete']:
            self.skipTest('An incomplete pilot has no coverage claim')
        prior = archive('turn-joint')
        self.assertEqual((prior['stepMm'],prior['wearerKg']), (10,[60,120]))
        self.assertEqual(archive('donning')['framesPerPack'], 9)
        for group in GROUPS:
            ceiling = self.arm[group]['options']['Chest']['any']
            for sample in COHORTS:
                before, after = (self.rows[group,v,sample] for v in VARIANTS)
                for entry in (before, after):
                    self.assertEqual(entry['gear'], 0)
                    self.assertEqual(entry['geometryClear'] + entry['harness'], len(COHORTS[sample]))
                    self.assertLessEqual(entry['allClear'], entry['geometryClear'])
                self.assertEqual((before['gained'], before['lost'], after['lost']), (0,0,0))
                self.assertEqual(after['allClear'], before['allClear'] + after['gained'])
                # Every drawing whose only obstacle was the chest already passed
                # the two-load stance gate in the earlier removal experiment.
                self.assertEqual(ceiling['gain'], ceiling['drawings'])
                self.assertEqual(after['gained'], before['harness'] - after['harness'])
                if sample == 'pooled':
                    self.assertLessEqual(after['allClear'], ceiling['after'])
                    for v in VARIANTS:
                        for k in COUNTS:
                            self.assertEqual(self.rows[group,v,sample][k],
                                sum(self.rows[group,v,s][k] for s in ('original','next')))
                else:
                    old = self.old[group,sample]
                    self.assertEqual(before['geometryClear'], old['geometryClear'])
                    self.assertEqual(before['allClear'], old['cases']['both']['allClear'])
                    self.assertLessEqual(after['gained'], ceiling[sample+'Gain'])
        for variant,sample in product(VARIANTS,COHORTS):
            for field in ('geometryClear','allClear'):
                a,b,c = (self.rows[g,variant,sample][field] for g in ('old','right','all'))
                self.assertTrue(max(0,a+b-len(COHORTS[sample])) <= c <= min(a,b))

    def raw_masks(self):
        if not self.data['complete'] or not (TURN/'identity.json').exists() or not (CHEST/'identity.json').exists():
            self.skipTest('Optional complete scratch recordings unavailable')
        old, digest = [], sha256()
        for i in range(0,128,4):
            raw = (TURN/f'{i}.json').read_bytes()
            digest.update(raw)
            batch = json.loads(raw)
            self.assertEqual(len(batch), 4)
            old.extend(batch)
        self.assertEqual(digest.hexdigest(), archive('turn-pair')['rawHash'])
        digest = sha256()
        masks = {k:set() for k in VARIANTS}
        for i, record in enumerate(old):
            blob = (CHEST/f'{i}.json').read_bytes()
            digest.update(str(i).encode()+b' '+blob)
            raw = json.loads(blob)
            for g in ('28','56'):
                self.assertEqual(len(record[g]),51)
                for j, (entries, changed) in enumerate(zip(record[g], raw[g], strict=True)):
                    self.assertEqual(len(entries),3)
                    right = entries[1]  # original left hip, curved right hip
                    self.assertFalse(right['hits'])
                    base = set(right['labels'])
                    for side in 'LR':
                        self.assertEqual(len(right[side]),2)
                        if any(right[side]):
                            base.add(f'{side} hip / {side} thigh')
                    fixed = {v for v in base if 'Chest' not in v}
                    initial, modified = changed
                    self.assertEqual(set(initial['labels']),base-fixed)
                    self.assertTrue(set(modified['labels']) <= base-fixed)
                    for variant, observation in zip(VARIANTS,changed,strict=True):
                        self.assertFalse(observation['gear'])
                        masks[variant].update((i,j,label) for label in fixed|set(observation['labels']))
        self.assertEqual(digest.hexdigest(), self.data['rawHash'])
        self.assertEqual(len(masks['before']),66)
        return old,masks

    def test_recorded_masks(self):
        _, masks = self.raw_masks()
        for group,sample in product(GROUPS,COHORTS):
            old,new = (event_drawings(masks[v],group,sample) for v in VARIANTS)
            self.assertTrue(new <= old)
            self.assertEqual(len(old), self.rows[group,'before',sample]['harness'])
            self.assertEqual(len(new), self.rows[group,'after',sample]['harness'])
            self.assertEqual(len(old-new), self.rows[group,'after',sample]['gained'])

    @unittest.skipUnless(os.environ.get('ODM_CHECK_SURVEY')=='1',
                         'Opt in to the pinned survey and contact environment')
    def test_standing_intersection(self):
        # Recompute the endpoint predicates directly, independent of the
        # archived threshold search. The middle point is an extra control.
        from scripts import nine_row_choice as choice
        old, masks = self.raw_masks()
        people = choice.sample()
        self.assertEqual(len(people),128)
        frames,_ = choice.rows.stance.templates()
        kit = choice.rows.geometry('LBD',10)
        passed = {}
        for pack in ('nominal','allowance'):
            models = choice.rows.moved(frames[pack],choice.rows.shift(kit,pack))
            self.assertEqual(len(models),9)
            passed[pack] = {i for i,(record,person) in enumerate(zip(old,people,strict=True))
                if all(f.margin(kg,person['profile']['stature'],record['plane'])>1e-8
                       for f in models for kg in (60,90,120))}
        joint = passed['nominal'] & passed['allowance']
        for group,sample in product(GROUPS,COHORTS):
            initial = None
            for v in VARIANTS:
                survivors = (joint & set(COHORTS[sample])) - event_drawings(masks[v],group,sample)
                if initial is None:
                    initial = survivors
                r = self.rows[group,v,sample]
                self.assertEqual((r['allClear'],r['gained'],r['lost']),
                                 (len(survivors),len(survivors-initial),len(initial-survivors)))


if __name__=='__main__':
    unittest.main()
