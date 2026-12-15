"""Offline checks for the three storage presets on the earlier drawings."""
from hashlib import sha256
from math import nextafter, inf
import unittest
from unittest.mock import patch

from scripts import nine_band_survey as study


PRESETS = ('short','middle','tall')


def counts(rows):
    def total(condition):
        return sum(r['count'] for r in rows if condition(r))
    return dict(drawings=sum(r['count'] for r in rows),nearest=total(lambda r:r['nearest'] in r['clear']),
                oracle=total(lambda r:bool(r['clear'])),
                **{k:total(lambda r:k in r['clear']) for k in PRESETS})


class Survey(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        profiles = study.read('project/rig-profiles.json')['profiles']
        cls.ref = {p['id']:p['stature'] for p in profiles if p['id'] in PRESETS}

    def test_nearest_stature_including_midpoints(self):
        self.assertEqual(tuple(study.PRESETS),PRESETS)
        for key in PRESETS:
            self.assertEqual(study.nearest(self.ref[key],self.ref),key)
        for a,b in zip(PRESETS,PRESETS[1:]):
            mid = (self.ref[a]+self.ref[b])/2
            self.assertEqual(study.nearest(nextafter(mid,-inf),self.ref),a)
            self.assertEqual(study.nearest(mid,self.ref),a)
            self.assertEqual(study.nearest(nextafter(mid,inf),self.ref),b)

    def test_nearest_fixed_and_oracle_are_different(self):
        # A fully clear archive alone cannot distinguish the four selection rules.
        rows = [
            dict(priorClear=True,nearest='short',clear=['middle','tall']),
            dict(priorClear=True,nearest='tall',clear=[]),
            dict(priorClear=False,nearest='middle',clear=['middle']),
            dict(priorClear=False,nearest='tall',clear=['short','middle'])]
        self.assertEqual(study.summary(rows),dict(
            all=dict(drawings=4,short=1,middle=3,tall=1,nearest=1,oracle=3),
            prior=dict(drawings=2,short=0,middle=1,tall=1,nearest=0,oracle=1)))

    def test_preset_identity_in_batches(self):
        adjusted = study.read('project/nine-band-adjust.json')
        original = study.read('project/nine-offset-guard.json')['pair']
        controls = [dict(id=k) for k in PRESETS]
        profiles = [dict(id=i) for i in range(128)]
        sample = (dict(turns=list(range(58)),layout=[]),controls,original,adjusted['chosen'],profiles)
        with patch.object(study,'draw',return_value=sample):
            batches = dict(study.batches())
        self.assertEqual(batches['controls']['tests'],dict(adjusted['chosen'],original=original))
        self.assertEqual(batches['controls']['tasks'],controls)
        for i in (0,64):
            batch = batches[str(i)]
            self.assertEqual(batch['tests'],adjusted['chosen'])
            self.assertEqual(batch['tasks'],profiles[i:i+64])
            self.assertEqual(study.baseline(batch),dict(turns=list(range(51,58)),layout=[],
                                                        tasks=profiles[i:i+64]))

    def test_prior_cohorts(self):
        archive = study.read(study.OUTPUT)
        ref = study.read('project/nine-turn-joint.json')
        expected = {r['cohort']:r['cases']['both']['allClear'] for r in ref['rows']
                    if r['group']=='all' and r['variant']=='right'}
        self.assertEqual(expected,dict(original=53,next=55))
        rows = archive['rows']
        self.assertEqual(sum(r['count'] for r in rows),128)
        self.assertTrue(all(type(r['priorClear']) is bool for r in rows))
        self.assertEqual(sum(r['count'] for r in rows if r['priorClear']),sum(expected.values()))

    def test_clear_masks(self):
        archive = study.read(study.OUTPUT)
        self.assertEqual(archive['referenceStatures'],self.ref)
        seen = set()
        for row in archive['rows']:
            self.assertEqual(set(row),{'priorClear','nearest','clear','count'})
            self.assertIs(type(row['count']),int)
            self.assertGreater(row['count'],0)
            self.assertIn(row['nearest'],PRESETS)
            self.assertEqual(row['clear'],[k for k in PRESETS if k in row['clear']])
            key = (row['priorClear'],row['nearest'],tuple(row['clear']))
            self.assertNotIn(key,seen)
            seen.add(key)

    def test_synthetic_controls(self):
        archive = study.read(study.OUTPUT)
        base = study.read('project/nine-fit-audit.json')
        self.assertEqual((base['originalPoses'],len(base['extraFrames'])),(51,7))
        self.assertEqual(len(archive['controls']),3)
        for k,row in zip(PRESETS,archive['controls'],strict=True):
            self.assertEqual(row['stature'],self.ref[k])
            prior, = [r for r in base['rows'] if r['shape']==k]
            self.assertEqual(row['plane'],prior['planeMm'])
            self.assertEqual(row['poses'],58)
            self.assertCountEqual(row['events'],(*PRESETS,'original'))
            for preset in PRESETS:
                self.assertEqual(row['events'][preset],[])
            expected = [[i,n,'L','harness','L thigh band'] for i in range(51,58) for n in (28,56)]
            self.assertCountEqual(row['events']['original'],expected if k=='tall' else [])

    def test_summary(self):
        report = study.read(study.OUTPUT)
        rows = report['rows']
        expected = dict(all=counts(rows),prior=counts([r for r in rows if r['priorClear']]))
        self.assertEqual(report['summary'],expected)
        expanded = [{k:v for k,v in r.items() if k!='count'} for r in rows for _ in range(r['count'])]
        self.assertEqual(study.summary(expanded),expected)
        self.assertEqual(expected['prior']['drawings'],108)
        self.assertEqual(report['poses'],58)
        self.assertEqual([sum(r['nearest']==k for r in expanded) for k in PRESETS],[24,77,27])
        for k in PRESETS:
            self.assertEqual(expected['all'][k],128)
            self.assertEqual(report['misses'][k],dict(reasons={},poses={}))
        self.assertEqual(report['first51'],expected)
        self.assertEqual(report['byMesh'],{'28':expected,'56':expected})
        # The additional baseline checks can veto a previous pass, independently
        # of whether these new storage volumes intersect anything.
        extra = report['extraHarness']
        self.assertTrue(0<=extra['lostFromPrior']<=extra['affected']<=128)
        self.assertLessEqual(extra['affected']-extra['lostFromPrior'],20)
        self.assertGreaterEqual(sum(extra['labels'].values()),extra['affected'])
        self.assertEqual(extra['afterBaseline'],dict.fromkeys(expected['prior'],108-extra['lostFromPrior']))
        for k in ('physicalFit','loadedMotion','adjustmentVerified'):
            self.assertIsNone(report[k])
        for key in ('project/nine-band-adjust.json','scripts/nine_band_survey.js',
                    'scripts/nine_band_survey.py'):
            self.assertEqual(report['sources'][key],sha256((study.ROOT/key).read_bytes()).hexdigest())
