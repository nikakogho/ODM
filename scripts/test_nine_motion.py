"""Paired layout comparisons with mesh disagreements and no raw motion output."""
import unittest
from scripts import nine_motion as study, nine_axes


class NineMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_controls(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['controls'],dict(instants=3,shoulder=18,belt=1,syntheticWaist=1))
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])
        self.assertIsNone(d['fullReplay'])

    def test_partitions(self):
        for key,size in [('missed',3),('turn',25),('scheduled',662)]:
            d = self.data[key]
            self.assertEqual(d['times'],size)
            self.assertEqual(d['samples'],size*13)
            for mode in study.MODES:
                m = d[mode]
                self.assertEqual(m['either'],sum(m['byShape'].values()))
                self.assertEqual(m['both']+m['either'],m['28']['any']+m['56']['any'])
                self.assertLessEqual(m['times'],size)
                for n in ('28','56'):
                    r = m[n]
                    self.assertLessEqual(r['any'],r['body']+r['belt']+r['other'])
                    self.assertLessEqual(r['any'],d['samples'])
                    self.assertEqual(r['any'],d[n]['shared']+d[n][mode+'Only'])

    def test_paired_crossings(self):
        for k,expected,belt,back,times in [('turn',22,21,4,11),('scheduled',25,24,4,14),('missed',23,13,19,3)]:
            d = self.data[k]
            for n in ('28','56'):
                self.assertEqual(d[n],dict(shared=expected,flatOnly=0,stackOnly=0))
                for mode in study.MODES:
                    r = d[mode][n]
                    self.assertEqual((r['body'],r['belt'],r['other']),(0,belt,back))
                    self.assertEqual(d[mode]['both'],expected)
                    self.assertEqual(d[mode]['times'],times)

    def test_marker_sensitivity(self):
        axes = study.read(nine_axes.OUTPUT)
        self.assertEqual(axes['sources'],nine_axes.sources())
        self.assertEqual(axes['missed']['original'],self.data['missed'])
        self.assertEqual(axes['scheduled']['original']['samples'],3510)
        self.assertIsNone(axes['fitVerified'])
        for key,expected in [('scheduled',dict(kept=0,added=1,removed=8)),
                             ('missed',dict(kept=5,added=0,removed=18))]:
            row = axes[key]
            for mode in study.MODES:
                for n in ('28','56'):
                    d = row['paired'][mode][n]
                    self.assertEqual(d,expected)
                    self.assertEqual(row['original'][mode][n]['any'],d['kept']+d['removed'])
                    self.assertEqual(row['alternative'][mode][n]['any'],d['kept']+d['added'])

    def test_synthetic(self):
        empty = dict(body=[],harness=[])
        belt = dict(body=[],harness=[[1,'Waist']])
        both = dict(body=[[0,'Trunk']],harness=[[1,'Waist'],[0,'L yoke']])
        rows = {(k,n):[[empty,empty],[empty,empty]] for k in study.IDS for n in study.GRIDS}
        rows[study.IDS[0],28] = [[both,belt],[empty,belt]]
        rows[study.IDS[0],56] = [[belt,empty],[empty,empty]]
        d = study.summarize(rows,range(2))
        self.assertEqual(d['28'],dict(shared=1,flatOnly=0,stackOnly=1))
        self.assertEqual(d['56'],dict(shared=0,flatOnly=1,stackOnly=0))
        self.assertEqual([d['flat']['28'][k] for k in ('body','belt','other','any')],[1,1,1,1])
        self.assertEqual(d['flat']['both'],1)
        self.assertEqual(d['stack']['both'],0)
        self.assertEqual(d['stack']['times'],2)
