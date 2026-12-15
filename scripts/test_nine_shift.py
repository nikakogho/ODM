"""Regression tests for paired pose results and the cost of moving the nine boxes."""
import unittest

from scripts import nine_shift as study


class Shift(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_selection(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['referenceDrawings'],d['recordedDrawings']),(221,65))
        self.assertEqual(len(set(d['rawIndices'])),5)
        self.assertTrue(all(i%12 for i in d['rawIndices']))
        self.assertIsNone(d['fitVerified'])
        self.assertIsNone(d['loadedMotion'])

    def test_changes_by_channel(self):
        hit = ('example',1,'harness',1,'Waist')
        panel = ('example',1,'harness',1,'R back')
        old = {(28,'three'):{hit},(56,'three'):set()}
        after = {(28,'three'):{panel},(56,'three'):{hit}}
        counts = study.summarize(after,old)
        self.assertEqual((counts['every'],counts['any'],counts['new'],counts['cleared']),(1,1,1,0))
        self.assertEqual(counts['newPairs'],{'1 / R back':1,'1 / Waist':1})

    def test_five_placements(self):
        expected = {'base':(1,18,9),'back5':(0,4,0),'back10':(0,0,0),
                    'up5':(1,18,1),'up10':(0,13,0)}
        for mode in study.motion.MODES:
            rows = self.data['layouts'][mode]
            self.assertEqual(set(rows),set(expected))
            for key,r in rows.items():
                ref,clip = r['reference'],r['recorded']
                self.assertEqual((ref['any'],clip['any'],clip['every']),expected[key])
                for group in ('recorded','reference'):
                    record = r[group]
                    self.assertEqual(record['cleared']+record['any'],rows['base'][group]['any'])
                    self.assertEqual((record['body'],record['new'],record['newPairs']),(0,0,{}))
                self.assertEqual((r['upMm'],r['backMm']),study.SHIFTS[key])
                for source in ('catalogue','listing'):
                    for moved,old in zip(r['centreRearMm'][source],rows['base']['centreRearMm'][source]):
                        self.assertAlmostEqual(moved-old,r['backMm'])
                for moved,old in zip(r['rearEdgeMm'],rows['base']['rearEdgeMm']):
                    self.assertAlmostEqual(moved-old,r['backMm'])
