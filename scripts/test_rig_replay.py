"""Offline scheduling, aggregate reconciliation and optional exact replay."""
from importlib.util import find_spec
import json
import shutil
import unittest

import numpy as np

from scripts import rig_replay as r


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((r.ROOT/'project/rig-replay.json').read_bytes())

    def test_clock_precedes_filtering(self):
        points = {k:np.zeros((26,3)) for k in r.rig.LABELS}
        points['RFWT'][[5,12],0] = np.nan
        selected, count = r.scheduled(points)
        self.assertEqual(count,dict(planned=3,kept=2,omitted=1))
        self.assertEqual(np.flatnonzero(selected).tolist(),[0,22])

    def test_manifest_and_counts(self):
        current = r.sources()
        # The live drawing code can gain other layouts. Reconcile the recorded
        # numerical output separately from its historical file fingerprints.
        for path,digest in self.data['hashes'].items():
            if path not in ('desk/rig-model.js','desk/rig-panels.js','scripts/rig_audit.js'):
                self.assertEqual(current[path],digest)
        self.assertEqual(self.data['recordings'],r.rig.source.PLAN['files'])
        self.assertEqual(self.data['options'],r.OPTIONS)
        self.assertEqual((self.data['stride'],self.data['start']),(12,0))
        self.assertEqual(self.data['counts'],{'01_02':dict(planned=363,omitted=50,kept=313),
                                              '01_04':dict(planned=359,omitted=10,kept=349)})
        self.assertEqual(len(self.data['groupCounts']),16)
        self.assertGreater(min(self.data['groupCounts'].values()),0)
        self.assertEqual(sum(self.data['groupCounts'].values()),662)
        total = self.data['overall']
        clips = self.data['byRecording']
        for key in ('sampled','matchedMedians'):
            self.assertEqual(total[key]['n'],662)
            for metric in ('n',*r.FLAGS):
                self.assertEqual(total[key][metric],sum(c[key][metric] for c in clips.values()))
        for group in [total,*clips.values()]:
            for flag in r.FLAGS:
                errors = group['disagreements'][flag]
                self.assertEqual(group['sampled'][flag]-errors['sampleOnly'],
                                 group['matchedMedians'][flag]-errors['medianOnly'])

    def test_extremes(self):
        overall = self.data['overall']
        for metric,n in [('elongation',53),('shortening',58)]:
            extreme = overall['extremes'][metric]
            self.assertEqual(extreme['aboveLibraryMax'],n)
            self.assertEqual(n,sum(v['extremes'][metric]['aboveLibraryMax']
                                   for v in self.data['byRecording'].values()))
            self.assertGreater(overall['sampled'][metric]['p95'],self.data['library'][metric]['max'])
            self.assertEqual((extreme['maxClip'],extreme['maxGroup'],extreme['maxPanel']),
                             ('01_02','right-step','L back'))
        self.assertEqual(overall['disagreements']['body'],dict(sampleOnly=123,medianOnly=24))
        self.assertEqual(overall['sampled']['self'],4)
        self.assertEqual(self.data['library']['self'],0)

    def test_variants_and_regions(self):
        variants = self.data['variants']
        expected = {'guided':(137,66,0),'floating':(13,95,177),'arc':(127,4,0),'wrap':(11,4,0)}
        self.assertEqual(set(variants),set(expected))
        for name,case in [('whole',self.data),*variants.items()]:
            total = case['overall']['sampled']
            self.assertEqual((total['n'],total['other'],total['degenerate']),(662,0,0))
            if name in expected:
                self.assertEqual((total['body'],total['self'],total['drifted']),expected[name])
            for flag in r.FLAGS:
                self.assertEqual(total[flag],sum(t['sampled'][flag] for t in case['byRecording'].values()))
                if flag!='degenerate':
                    parts = [p[flag] for p in case['sampledRegions'].values()]
                    self.assertLessEqual(max(parts),total[flag])
                    self.assertGreaterEqual(sum(parts),total[flag])
            for metric in r.METRICS:
                pos = case['overall']['extremes'][metric]['maxPanel']
                self.assertAlmostEqual(case['sampledRegions'][pos][metric],total[metric]['max'],delta=1e-5)
        self.assertEqual(variants['floating']['library']['body'],0)
        self.assertEqual(variants['floating']['sampledRegions']['R front']['drifted'],154)
        self.assertEqual(variants['arc']['sampledRegions']['R back']['body'],104)
        self.assertEqual(variants['arc']['sampledRegions']['L hip']['self'],4)
        wrap = variants['wrap']
        self.assertEqual((wrap['library']['body'],wrap['library']['self']),(0,0))
        self.assertEqual(wrap['overall']['extremes']['elongation']['aboveLibraryMax'],56)
        for side in ('L','R'):
            self.assertEqual(wrap['sampledRegions'][side+' back']['body'],0)
            for area in (' front',' hip'):
                self.assertEqual(wrap['sampledRegions'][side+area],
                                 variants['arc']['sampledRegions'][side+area])

    @unittest.skipUnless(find_spec('ezc3d') and shutil.which('node') and all(
        (r.ROOT/'tmp/pose-study'/(k+'.c3d')).is_file() for k in r.rig.source.PLAN['files']),
        'Requires local CMU recordings, Node and ezc3d')
    def test_reproduction(self):
        self.assertEqual({k:v for k,v in r.report().items() if k!='hashes'},
                         {k:v for k,v in self.data.items() if k!='hashes'})


if __name__=='__main__':
    unittest.main()
