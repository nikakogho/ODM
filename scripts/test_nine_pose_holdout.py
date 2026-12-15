"""Offline checks for selection, mesh replication and fixed-wall conditioning."""
from collections import Counter
import unittest

from scripts import nine_pose_holdout_report as study


class Holdout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.events = {(r['shape'],r['mesh']):r for r in cls.data['rows']}

    def test_clock(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['independentRecordings'],0)
        self.assertIsNone(d['physicalFit'])
        counts = Counter()
        source = study.read('project/rig-poses.json')['counts']
        for clip,row in d['counts'].items():
            counts.update(row)
            self.assertEqual(row['raw'],source[clip]['total'])
            self.assertEqual(row['complete'],source[clip]['kept'])
            self.assertEqual(row['missing'],source[clip]['omitted'])
            self.assertEqual(row['scheduled'],row['additional']+row['turn']+row['window'])
        self.assertEqual(counts,dict(raw=8644,complete=7910,missing=734,earlierUnique=120,
                                     scheduled=662,additional=608,turn=49,window=5))
        self.assertEqual(len(d['groups']),14)
        self.assertEqual(sum(d['groups'].values()),608)
        self.assertFalse({'left-turn','right-turn'} & d['groups'].keys())

    def test_separate_recordings_and_groups(self):
        windows = {(r['clip'],r['frame']+k) for r in study.read(study.hold.hand.OUTPUT)['rows']
                   for r in r['events'] for k in range(-12,13)}
        self.assertEqual(len(self.events),6)
        for shape,n in [('short',32),('middle',7),('tall',2)]:
            row = self.events[shape,28]
            hits = row['events']
            self.assertEqual(hits,self.events[shape,56]['events'])
            self.assertEqual(n,len(hits))
            self.assertEqual(n,len({(r['clip'],r['frame']) for r in hits}))
            self.assertEqual(Counter(r['clip'] for r in hits),row['byClip'])
            self.assertEqual(Counter(r['group'] for r in hits),row['byGroup'])
            for r in hits:
                self.assertTrue(r['parts'])
                self.assertNotIn((r['clip'],r['frame']),windows)
                self.assertEqual(r['frame']%12,0)
                self.assertIn(r['group'],self.data['groups'])

    def test_conditional_wall(self):
        for mesh in (28,56):
            self.assertIsNone(self.events['middle',mesh]['withinWall'])
            for shape,frames,hits in [('short',388,23),('tall',283,0)]:
                row = self.events[shape,mesh]
                for mass in (60,120):
                    self.assertEqual(row['withinWall'][str(mass)],dict(frames=frames,hits=hits))
                    self.assertEqual(sum(mass in r['withinWallKg'] for r in row['events']),hits)
            sample, = [r for r in self.events['short',mesh]['events'] if (r['clip'],r['frame'])==('01_02',780)]
            self.assertEqual(sample['withinWallKg'],[60,120])
            self.assertEqual(sample['group'],'forward-lean')
            self.assertEqual(set(sample['parts']),{'L hand','L thumb','R hand','R thumb'})
