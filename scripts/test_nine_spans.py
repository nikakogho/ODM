"""Control for lost observations and keep wall conflicts in the totals."""
import unittest
from scripts import nine_spans_replay as replay

screen,b = replay.screen,replay.b


class Spans(unittest.TestCase):
    def test_map(self):
        data = b.read(screen.ref.OUTPUT)
        self.assertEqual(data['summary'],screen.ref.summarize(data['rows']))
        self.assertEqual(len(data['rows']),9)
        self.assertEqual(data['summary']['bend']['parts'],['L forearm'])
        for span in ('lower','lowerProjected'):
            self.assertEqual(data['summary'][span]['count'],0)
        self.assertEqual(data['summary']['bend']['count'],196)
        for span in ('upper','upperProjected'):
            self.assertEqual(data['summary'][span]['parts'],['L hand','R hand'])

    def test_selection(self):
        data = b.read(screen.OUTPUT)
        modes = data['selected']
        self.assertEqual(len(data['options']),49*49)
        self.assertEqual(data['options'][0]['counts'],[130,37,83,79])
        self.assertEqual(modes['lower']['high'],0)
        self.assertEqual(modes['upper']['low'],0)
        self.assertEqual([max(modes[k]['counts']) for k in ('junction','lower','upper','paired')],
                         [81,110,80,2])
        def score(r):
            return max(r['counts']),sum(r['counts']),r['maxExtraMm']
        self.assertEqual(score(modes['paired']),min(map(score,data['options'])))
        self.assertIsNone(data['balanced'])

    def test_rebalanced(self):
        data = b.read(replay.OUTPUT)
        self.assertEqual(data['sources'],replay.sources())
        self.assertIsNone(data['physicalFit'])
        self.assertIsNone(data['loadedMotion'])
        for name,report in data['reports'].items():
            self.assertEqual(len(report['results']),9)
            smallest = min(min(r['geometry']['interiorMm']) for r in report['results'])
            counts = [sum(report['totals'][k][m]['includingWall'] for k in ('first','second'))
                      for m in screen.inputs.replay.cases.MODES]
            if name=='best':
                self.assertTrue(-4.1<smallest<-4)
                self.assertEqual(counts,[1,0,3,2])
            else:
                self.assertEqual(name,'sameJunction')
                self.assertTrue(13.5<smallest<13.6)
                self.assertEqual(counts,[1,2,6,2])
            self.assertEqual(replay.summarize(report['results']),report['totals'])
            for row in report['results']:
                geometry = row['geometry']
                self.assertFalse(geometry['boxHits'])
                self.assertAlmostEqual(geometry['roomKg']+geometry['frameKg'],3.69)
                self.assertGreater(geometry['rearHeelMm'],0)
                for group in row['results']:
                    for mode,v in enumerate(group['counts']):
                        codes = [p['code'] for p in group['problems'] if p['mode']==mode]
                        self.assertEqual(sum(c<0 for c in codes),v['wall'])
                        self.assertEqual(sum(c>0 for c in codes),v['blocked'])
                        self.assertLessEqual(v['clean'],len(codes))
                        self.assertEqual(v['before']+v['added']-v['removed'],len(codes))
            for clip in ('first','second'):
                for v in report['totals'][clip].values():
                    self.assertEqual(v['includingWall'],v['wall']+v['blocked'])
