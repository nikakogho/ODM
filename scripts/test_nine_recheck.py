"""Ensure we retain sensitive crossings without double counting marker estimates."""
import unittest

from scripts import nine_recheck as study


class Recheck(unittest.TestCase):
    def test_pairing(self):
        sample = {'example':[(41,0),(45,1)]}
        empty = dict(body=[],harness=[])
        hit = dict(body=[],harness=[[1,'Waist']])
        old = {('example',n):[[hit,empty],[empty,hit],[hit,hit],[empty,empty]]
               for n in study.motion.GRIDS}
        after = {key:[[empty,empty],[hit,hit],[empty,empty],[empty,empty]] for key in old}
        counts = study.compare(sample,old,after,['three','four'])
        self.assertEqual(counts['selected'],2)
        self.assertEqual(counts['flat']['base']['every'],1)
        self.assertEqual(counts['flat']['base']['any'],1)
        self.assertEqual(counts['flat']['back10']['new'],1)
        self.assertEqual(counts['stack']['base']['any'],2)
        self.assertEqual(counts['stack']['back10']['cleared'],1)
        self.assertEqual(counts['stack']['back10']['new'],0)

    def test_coverage(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        for key in ('previouslyClear','loadedMotion','fitVerified'):
            self.assertIsNone(d[key])
        for section,count,times in [('firstPaired',165,119),('firstSingle',0,0),('secondSingle',127,73)]:
            r = d[section]
            self.assertEqual((r['selected'],r['instants']),(count,times))
            for mode in study.motion.MODES:
                old,after = r[mode]['base'],r[mode]['back10']
                self.assertEqual(old['any'],count)
                self.assertEqual(after['cleared']+after['any'],count)
                self.assertEqual(len(after['channels']),4 if section=='firstPaired' else 2)
                self.assertLessEqual(after['every'],after['any'])
                self.assertEqual((after['any'],after['newPairs'],after['body']),(0,{},0))
                self.assertTrue(all(hits==0 for hits in after['channels'].values()))
        self.assertEqual(d['firstPaired']['flat']['base']['every'],9)
        self.assertEqual(d['secondSingle']['flat']['base']['every'],127)
