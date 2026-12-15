"""Paired detections count a profile and instant, even with multiple crossed parts."""
import json
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from time import monotonic

from scripts import nine_clip as clip


class ClipLogic(unittest.TestCase):
    def test_missing_frames_split_runs(self):
        t = clip.tally({('one',11),('one',12),('one',14),('two',14),('two',15)})
        self.assertEqual((t['drawings'],t['times'],t['runs'],t['longest']),(5,4,3,2))
        self.assertEqual((t['missedRuns'],t['sampled'],t['between']),(2,1,4))

    def test_detect_different_parts_and_mesh_disagreement(self):
        a = dict(body=[],harness=[[0,'Waist']])
        b = dict(body=[],harness=[[1,'R back']])
        z = dict(body=[],harness=[])
        data = {('p',28):[[a,z],[a,a],[z,a],[a,z],[b,a],[z,a]],
                ('p',56):[[a,z],[a,a],[z,a],[a,z],[b,z],[z,a]]}
        r = clip.compare(data,[11,12,14],[0,3],['p'])
        self.assertEqual(r['flat']['consistent']['drawings'],2)
        self.assertEqual(r['flat']['samePair']['drawings'],1)
        self.assertEqual(r['flat']['pairs'],{'0 / Waist':1})
        self.assertEqual(r['stack']['originalOnly'],1)
        self.assertEqual(r['flatOnly']['consistent']['drawings'],1)
        self.assertEqual(r['flatOnly']['any']['drawings'],2)
        self.assertEqual(r['stackOnly']['consistent']['drawings'],1)
        self.assertEqual(r['joint']['drawings'],0)

    def test_cache_invalidates_on_pose_input_and_rejects_damage(self):
        batches = clip.batches
        with TemporaryDirectory() as folder, patch.object(batches,'CACHE',Path(folder)), \
                patch.object(batches.motion,'IDS',['p']), patch.object(batches.motion,'GRIDS',[28]), \
                patch.object(batches.subprocess,'check_output',return_value=b'[[{},{}]]') as run:
            for pose in (1,1,2):
                batches.evaluate([pose],[[0]],{},monotonic()+10)
            self.assertEqual(run.call_count,2)
            for p in Path(folder).glob('*.json'):
                r = json.loads(p.read_bytes())
                r['rows'] = []
                p.write_text(json.dumps(r),encoding='utf8')
            with self.assertRaisesRegex(ValueError,'Damaged checkpoint'):
                batches.evaluate([1],[[0]],{},monotonic()+10)


class ClipResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = clip.read(clip.OUTPUT)

    def test_coverage(self):
        d = self.d
        self.assertEqual(d['sources'],clip.sources())
        self.assertEqual(d['totalTimes'],4346)
        self.assertEqual(d['incomplete'],618)
        for key in ('original','alternative'):
            r = d['matched'][key]
            self.assertEqual((r['times'],r['samples']),(3224,41912))
        only = d['originalOnly']
        self.assertEqual((only['times'],only['samples']),(504,6552))
        self.assertIsNone(d['secondRecording'])
        self.assertIsNone(d['fitVerified'])
        self.assertIsNone(d['loadedMotion'])

    def test_persistent_cases(self):
        a = self.d['matched']['agreement']
        self.assertEqual(a['joint']['drawings'],9)
        self.assertEqual(a['joint']['times'],5)
        self.assertEqual(a['joint']['runs'],7)
        for k in ('flat','stack'):
            self.assertEqual(a[k+'Only']['any']['drawings'],0)
            self.assertEqual(a[k]['pairs'],{'1 / Waist':8,'1 / R back':3})
            self.assertEqual(a[k]['samePair']['drawings'],9)
            self.assertEqual((a[k]['originalOnly'],a[k]['alternativeOnly']),(145,11))
            self.assertEqual(self.d['originalOnly'][k]['either'],0)

    def test_agreement(self):
        matched = self.d['matched']
        results = matched['agreement']
        for k in ('flat','stack'):
            row = results[k]
            self.assertEqual(row['originalBoth'],matched['original'][k]['both'])
            self.assertEqual(row['alternativeBoth'],matched['alternative'][k]['both'])
            for label in ('original','alternative'):
                self.assertEqual(row[label+'Only']+row['consistent']['drawings'],row[label+'Both'])
            self.assertLessEqual(row['samePair']['drawings'],row['consistent']['drawings'])
            self.assertGreaterEqual(row['consistent']['between'],5)
            self.assertEqual(row['consistent']['sampled'],0)
            self.assertEqual(row['consistent']['runs'],row['consistent']['missedRuns'])
            only = self.d['originalOnly']
            self.assertEqual(only['agreement'][k]['consistent']['drawings'],only[k]['both'])
            for n in ('28','56'):
                pair = matched['paired'][k][n]
                self.assertEqual(pair['kept']+pair['added'],matched['alternative'][k][n]['any'])
                self.assertEqual(pair['kept']+pair['removed'],matched['original'][k][n]['any'])
