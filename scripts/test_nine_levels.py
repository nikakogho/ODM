"""Audit matched positions, plane decomposition and same-frame arm comparisons."""
import unittest
import numpy as np
from scipy.optimize import minimize_scalar
from scripts import nine_targets as targets

l,b = targets.levels,targets.b


class Levels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = b.read(l.OUTPUT)
        cls.t = b.read(targets.OUTPUT)

    def test_box_gap(self):
        rng = np.random.default_rng(473)
        for _ in range(100):
            a,z,c = rng.normal(size=(3,3))
            size = rng.uniform(.1,2,3)
            gap,t = l.box_distance(a,z,c,size)
            def independent(u):
                p = a+u*(z-a)
                return np.linalg.norm(p-np.clip(p,c-size*.5,c+size*.5))
            self.assertAlmostEqual(independent(t),gap)
            self.assertAlmostEqual(min(independent(0),independent(1),
                minimize_scalar(independent,bounds=(0,1),method='bounded',options={'xatol':1e-11}).fun),gap)
        checks = [c for row in self.study['rows'] for c in row['checks']]
        self.assertEqual(len(checks),45)
        self.assertTrue(24.92<min(c['minBoxMm'] for c in checks)<24.93)
        self.assertFalse(any(c['withinRadius'] for c in checks))

    def test_totals(self):
        self.assertEqual(self.t['sources'],targets.sources())
        for d in (self.study,self.t):
            self.assertIsNone(d['physicalFit'])
            self.assertIsNone(d['loadedMotion'])
        self.assertEqual(l.summary(self.study['rows'],self.study['links']),self.study['totals'])
        totals = self.study['totals']['combined']
        self.assertEqual([t['sameSpan'] for t in totals],[4,0,0,20])
        self.assertFalse(any(t['sameTip'] for t in totals))
        self.assertEqual([t['levels'][-1]['wall'] for t in totals],[420,82,774,502])
        self.assertEqual([t['levels'][-1]['arm'] for t in totals],[16,4,12,29])
        for t in totals:
            self.assertEqual(t['n'],46311)
            for v in t['levels']:
                self.assertLessEqual(v['tipBoth'],v['tip'])
                self.assertLessEqual(v['tip'],v['arm'])
                self.assertEqual(v['upper']+v['lower'],v['arm'])
                self.assertEqual(v['other'],0)
                if v['level']==25:
                    self.assertEqual(v['offsetOnly'],v['wall'])
                    self.assertEqual(v['angleOnly'],v['wall'])

    def test_case_identity(self):
        for source,trial in zip(self.study['rows'],self.t['rows'],strict=True):
            self.assertEqual((source['kg'],source['shape']),(trial['kg'],trial['shape']))
            expected = set()
            for group in source['results']:
                for event in group['events']:
                    levels = {s['level'] for s in event['seen'] if s['wall']}
                    self.assertEqual(levels,{w['level'] for w in event['walls'] if w['gap']<=0})
                    if 100 in levels and 25 not in levels:
                        expected.add((group['label'],event['index'],event['mode']))
            actual = [(x['label'],x['index'],x['mode']) for x in trial['records']]
            self.assertEqual(len(actual),len(expected))
            self.assertEqual(set(actual),expected)
            for x in trial['records']:
                self.assertIn(len(x['arms']),(1,2))
                self.assertEqual(x['status']=='outOfRange',any(a['miss']>0 for a in x['arms']))
        combined = self.t['totals']['combined']
        self.assertEqual([t['total'] for t in combined],[419,82,768,500])
        self.assertEqual([t['support'] for t in combined],[3,6,13,0])
        self.assertEqual([t['clear'] for t in combined],[416,76,755,500])
        self.assertTrue(all(t['wall']==t['outOfRange']==0 for t in combined))
        groups = l.r.inputs.study.GROUPS
        for name,labels in dict(groups,combined=groups['first']+groups['second']).items():
            self.assertEqual(self.t['totals'][name],targets.summarize(self.t['rows'],labels))
