"""Match baseline and whole-sample failures by observation and case."""
import unittest
from scripts import nine_both as study


class Both(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.b.read(study.OUTPUT)
        cls.control = study.b.read(study.l.OUTPUT)
        cls.targets = study.b.read(study.prior.OUTPUT)

    def test_replay(self):
        data = self.data
        self.assertEqual(data['sources'],study.sources())
        self.assertIsNone(data['physicalFit'])
        self.assertIsNone(data['loadedMotion'])
        self.assertEqual(data['totals'],study.summary(data['rows'],self.control,self.targets))
        for row,prior in zip(data['rows'],self.control['rows'],strict=True):
            self.assertEqual((row['kg'],row['shape']),(prior['kg'],prior['shape']))
            for g,ref in zip(row['results'],prior['results'],strict=True):
                self.assertEqual((g['label'],g['n']),(ref['label'],ref['n']))
                for event in g['events']:
                    if event['status']=='range':
                        self.assertTrue(event['flag'])
                        self.assertEqual((row['kg'],row['shape'],event['index']),(120,'middle',4279))
                        self.assertEqual(event['misses'][0]['side'],'R')
                        self.assertTrue(.0025<event['misses'][0]['mm']<.0027)
                        self.assertGreater(event['misses'][0]['handMm'],440)
                    elif event['status']=='wall':
                        self.assertLessEqual(event['wall'],0)
                    else:
                        self.assertTrue(any(h['gap']<=10 for h in event['hits']))

    def test_failures_preserved(self):
        t = self.data['totals']
        rows = t['combined']
        self.assertEqual([r['blocked'] for r in rows],[8,6,20,18])
        self.assertEqual([r['range'] for r in rows],[0,0,1,1])
        self.assertEqual([r['wall'] for r in rows],[1,0,6,2])
        self.assertEqual([r['support'] for r in rows],[7,6,13,15])
        self.assertEqual([r['comparisons']['selective']['added'] for r in rows],[0,0,1,1])
        self.assertEqual([r['comparisons']['selective']['blocked'] for r in rows],[20,10,31,31])
        for mode,row in enumerate(rows):
            self.assertEqual(row['n'],46311)
            self.assertEqual(row['blocked'],sum(t[k][mode]['blocked'] for k in ('first','second')))
            for prev in row['comparisons'].values():
                self.assertEqual(prev['kept']+prev['cleared'],prev['blocked'])
                self.assertEqual(prev['kept']+prev['added'],row['blocked'])
