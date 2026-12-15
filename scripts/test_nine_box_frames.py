"""Check the archived intervening contact. Replay only from locally cached clips."""
from importlib.util import find_spec
import json
import subprocess
import unittest

from scripts import nine_box_frames as study
from scripts import nine_box_witness as witness


class InterveningFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.found = cls.data['found']
        events = study.read('project/nine-hand-review.json')['rows']
        cls.windows = {(e['clip'],e['frame']+delta) for row in events for e in row['events']
                       for delta in range(-12,13)}

    def test_outside_previous_schedule_and_windows(self):
        row = self.found
        self.assertEqual((row['clip'],row['frame'],row['index'],row['shape']), ('01_02',790,487,'short'))
        self.assertNotEqual(row['frame']%12,0)
        self.assertNotIn((row['clip'],row['frame']),self.windows)
        self.assertEqual(len(self.windows),75)
        self.assertNotIn('pose',row)
        self.assertRegex(row['poseDigest'],r'^[0-9a-f]{64}$')
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['eligible'],7182)
        self.assertEqual(self.data['screened'],row['index']+1)
        for key in ('continuousContact','physicalFit','loadedMotion'):
            self.assertIsNone(self.data[key])

    def test_both_meshes_have_positive_witnesses(self):
        row = self.found
        self.assertCountEqual(row['common'], ['R hand','R thumb'])
        for mesh in ('coarse','fine'):
            for label in row['common']:
                self.assertGreater(row[mesh][label]['insideMm'],0)
        previous = study.read(witness.OUTPUT)
        self.assertEqual(self.data['box'],previous['box'])
        window = self.data['window']
        self.assertCountEqual(window['frames']+window['missing'],range(row['frame']-12,row['frame']+13))
        self.assertIn(row['frame'],window['frames'])
        for mesh in (28,56):
            detail, = [r for r in window['rows'] if r['mesh']==mesh]
            self.assertCountEqual([k for i,k in detail['bodyHits'] if i==row['frame']],row['common'])
            self.assertEqual(sorted(m['kg'] for m in detail['centralMargins']),[60,120])
            for m in detail['centralMargins']:
                self.assertAlmostEqual(m['planeMm']-detail['centralBodyReachMm'],m['bodyMm'])
                self.assertAlmostEqual(m['planeMm']-detail['centralFrontMm'],m['boxMm'])
            check, = [r for r in previous['rows'] if r['shape']==row['shape'] and r['mesh']==mesh]
            self.assertEqual(check['samples'],730)
            self.assertEqual(check['body'],[])

    def test_cached_frame_with_original_whole_box_worker(self):
        if not all(find_spec(name) for name in ('numpy','ezc3d')):
            self.skipTest('Local motion replay needs NumPy and ezc3d')
        clips = study.read('project/rig-poses.json')['hashes']
        if not all((study.ROOT/'tmp/pose-study'/(clip+'.c3d')).is_file() for clip in clips):
            self.skipTest('Motion recordings are not cached locally')
        row = self.found
        records = study.records()
        keys = {(v['clip'],v['frame']) for v in records}
        self.assertEqual(len(keys),len(records))
        self.assertTrue(keys.isdisjoint(self.windows))
        self.assertFalse(any(i%12==0 for _,i in keys))
        record = records[row['index']]
        self.assertEqual((record['clip'],record['frame']),(row['clip'],row['frame']))
        # Address the source frame directly, independent of selection and skipped frames.
        from scripts import rig_replay as replay
        raw = replay.rig.source.load(row['clip'], replay.rig.LABELS)
        frame = row['frame']
        single = {k:v[frame:frame+1] for k,v in raw.items()}
        vectors,_ = replay.rig.features(replay.rig.project(single)[0])
        self.assertTrue(record['pose']==replay.pose(vectors[0]))
        self.assertEqual(row['poseDigest'],witness.field.transfer.digest(replay.pose(vectors[0])))
        self.assertEqual(study.scan([record])['found'],dict(row,index=0))

        profile, = [p for p in study.read('project/rig-profiles.json')['profiles'] if p['id']==row['shape']]
        args = dict(tasks=[profile],turns=[record['pose']],tests=dict(box=study.read(witness.OUTPUT)['box']),
                    layout=witness.grid.e.prior.pair.cases.prior.rows.geometry('LBD',10))
        rows = json.loads(subprocess.check_output(['node','-e',witness.WORKER], cwd=witness.ROOT,
                          input=json.dumps(args,allow_nan=False), text=True, timeout=40))
        self.assertEqual([r['mesh'] for r in rows],[28,56])
        for result,mesh in zip(rows,('coarse','fine'),strict=True):
            self.assertEqual(result['samples'],1)
            self.assertCountEqual(result['body'],[[0,name] for name in row[mesh]])
