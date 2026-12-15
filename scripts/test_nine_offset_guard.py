"""Independent checks of frame coverage, surface counts and worker controls."""
from hashlib import sha256
from itertools import product
from math import prod
import unittest

from scripts import nine_offset_guard as study


class OffsetGuard(unittest.TestCase):
    def test_selection(self):
        d = study.read(study.OUTPUT)
        old = study.read(study.prior.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['workerHash'],sha256(study.WORKER.encode()).hexdigest())
        self.assertEqual(d['pair'],old['representative'])
        self.assertAlmostEqual(sum(8*prod(b['halfMm']) for b in d['pair'])/1e6,1.90)
        full, = [v for v in old['rows'] if v['mask']=='guarded']
        grid = study.read('project/nine-lower-map.json')
        common, = [v for v in grid['rows'] if (v['shape'],v['mask'])==('common','guarded')]
        bits = int(common['blockedHex'],16)
        for b,outer in zip(d['pair'],full['boxes'],strict=True):
            self.assertEqual(b['centerMm'],outer['centerMm'])
            self.assertTrue(all(0<x<y for x,y in zip(b['halfMm'],outer['halfMm'],strict=True)))
            spans = [range(a,z) for a,z in zip(outer['lo'],outer['hi'],strict=True)]
            self.assertFalse(any((bits>>(x+48*(y+24*z)))&1 for x,y,z in product(*spans)))
        self.assertEqual(d['originalPoses'],734)
        prior = study.read('project/nine-pose-holdout.json')['counts']
        missed = study.read('project/nine-leg-coverage.json')['extra']
        expected = {k:r['complete']-r['earlierUnique']-r['additional']-sum(c==k for c,_ in missed)
                    for k,r in prior.items()}
        self.assertEqual(d['omitted'],expected)
        self.assertEqual(sum(d['omitted'].values()),old['omittedFrames'])
        for k in ('continuousClearance','mountingSpace','loadedMotion','physicalFit'):
            self.assertIsNone(d[k])

    def test_omitted_frames(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(sorted(r['shape'] for r in d['rows']),['middle','short','tall'])
        for shape in d['rows']:
            self.assertEqual(shape['gear']['checks'],7178*2*9)
            self.assertEqual(shape['gear']['events'],[])
            self.assertEqual([r['mesh'] for r in shape['rows']],[28,56])
            for r in shape['rows']:
                self.assertEqual(len(r['counts']),12)
                self.assertEqual(set(r['counts'].values()),{7178*2})
                self.assertTrue(r['broad'].keys()<=r['counts'].keys())
                self.assertTrue(all(0<v<=7178*2 for v in r['broad'].values()))
                self.assertEqual(r['broad'],{'L thigh band':{'short':125,'middle':150,'tall':259}[shape['shape']]})
                frames = [1292,1312,1313,1314,1315,1318,1319] if shape['shape']=='tall' else []
                self.assertEqual(r['events'],[dict(clip='01_02',side='L',target='L thigh band',frame=i)
                                              for i in frames])
                if frames:
                    self.assertEqual(len(r['shrinkMm']),7)
                    self.assertGreater(min(r['shrinkMm']),0)

    def test_enclosing_and_remote_control(self):
        step, = [p for p in study.read('project/rig-poses.json')['poses'] if p['id']=='right-step']
        args = study.inputs([dict(pose=step)])
        args['tasks'] = args['tasks'][:1]
        args['tests']['pair'] = [dict(centerMm=[0]*3,halfMm=[2000]*3),
                                 dict(centerMm=[10000]*3,halfMm=[1]*3)]
        r, = study.sweep(args)['rows']
        self.assertEqual(sorted(r['gear']['events']),[[0,0,k] for k in range(9)])
        for result in r['rows']:
            self.assertEqual(len(result['counts']),12)
            self.assertEqual(sorted(result['events']),sorted([0,0,k] for k in result['counts']))
