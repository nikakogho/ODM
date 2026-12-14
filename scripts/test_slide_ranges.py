"""Check geometry domains, independent mass sums, contact solutions and sampled failures."""
from itertools import product
import unittest

from scripts import slide_ranges as study


class DepthTrials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.m.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.boxes = study.items()

    def test_geometry(self):
        self.assertEqual(self.data['sources'],study.hashes())
        self.assertEqual(len(self.rows),13)
        self.assertEqual(self.data['presets'],study.PRESETS)
        for r in self.rows:
            meshes=[v for v in self.data['meshes'] if v['id']==r['profile']]
            self.assertEqual([v['n'] for v in meshes],[28,56])
            self.assertEqual(study.available(self.boxes,meshes,'raw'),r['ranges'])
            for key in r['possible']:
                moved=study.move(self.boxes,study.PRESETS[key])
                self.assertTrue(study.fits(r['ranges'],study.PRESETS[key]))
                for b,old in zip(moved,self.boxes,strict=True):
                    self.assertEqual(b['centre'][:2],old['centre'][:2])
                    z=b['centre'][2]
                    self.assertGreaterEqual(z-b['mm'][2]/2,-420)
                    self.assertLessEqual(z+b['mm'][2]/2,350)
                    delta=z-old['centre'][2]
                    for record in meshes:
                        for x in record['boxes'][b['index']]['raw']:
                            self.assertFalse(x['lo']<=delta<=x['hi'])

    def test_weighted_centres(self):
        for setting in study.PRESETS.values():
            boxes=study.move(self.boxes,setting)
            for j,c in enumerate(study.centres(boxes)):
                front=boxes[:2]+boxes[9:]
                for i,k in [(1,'heightMm'),(2,'forwardMm')]:
                    group=sum(b['centre'][i]*b['kg'][j] for b in front)/4.8
                    moment=sum(b['centre'][i]*b['kg'][j] for b in boxes)
                    self.assertAlmostEqual((moment+group*c['missingKg'])/24,c[k])

    def test_roots(self):
        self.assertEqual([r['profile'] for r in self.rows if r['twoTrials']],['smaller-shorter','short','light'])
        expected=list(product((60,80,120),(23.26,23.46)))
        for r in self.rows:
            self.assertEqual(bool(r['twoTrials']),min(t['marginMm'] for t in r['limits'])>=0)
            self.assertEqual([(v['kg'],v['placed']) for v in r['tests']],expected)
            for trial in r['tests']+r['twoTrials']:
                s=trial['solution']
                self.assertEqual(trial['mm'],20)
                self.assertGreater(s['wallGapMm'],0)
                self.assertGreaterEqual(s['share'],.1)
                self.assertLess(max(s['residuals'].values()),1e-7)
                self.assertLess(s['wrenchError'],1e-7)

    def test_replay(self):
        self.assertEqual(len(self.data['replay']),48)
        self.assertTrue(all(v['count']>0 for v in self.data['replay']))
        for r in self.rows:
            keys=r['possible']+(['two'] if r['twoTrials'] else [])
            for key in keys:
                both=[v for v in self.data['replay'] if v['profile']==r['profile'] and v['setting']==key]
                self.assertEqual([v['mesh'] for v in both],[28,56])
                for v in both:
                    self.assertEqual((v['poses'],v['samples']),(17,165))
                    self.assertEqual(len(v['frames']),v['count'])
                    if v['count']:
                        self.assertEqual(v['first'][:2],v['frames'][0])
                    if key==r['setting']:
                        self.assertGreater(v['count'],0)
                        self.assertTrue(set(v['boxes']) & {0,1})
