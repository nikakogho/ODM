"""Ensure channels, body shapes and raw recording times are paired without double counting."""
import unittest
from unittest.mock import patch

from scripts import nine_replay as replay


class SplitReplay(unittest.TestCase):
    def test_changed_pairs(self):
        channels = {'a':{('p',0):{(4,'Palm'),(7,'Hand')},('p',2):{(8,'R arm')}},
                    'b':{('p',0):{(7,'Hand')},('q',2):{(4,'Thumb')}}}
        a = replay.summarize(channels)
        self.assertEqual(a['any']['drawings'],3)
        self.assertEqual(a['any']['times'],2)
        self.assertEqual(a['every'],1)
        self.assertEqual(a['samePairs'],{'7 / Hand':1})
        self.assertEqual((a['onlyPower'],a['onlyBrakes'],a['both']),(1,1,1))

    def test_different_offsets(self):
        empty = dict(body=[],harness=[])
        hit = dict(body=[[7,'L hand']],harness=[])
        old = {('shape',n):[empty,hit,hit,empty,hit] for n in replay.GRIDS}
        new = {('shape',n):[empty,hit,empty,hit,empty] for n in replay.GRIDS}
        with patch.object(replay,'IDS',['shape']):
            paired = replay.compare([old,new],[8,10],[0,2])
            other = replay.compare([old,new],[9],[4])
        self.assertEqual((paired['still'],paired['cleared'],paired['added']),(1,1,0))
        self.assertEqual(paired['split']['every'],0)
        self.assertEqual(paired['extra']['every'],1)
        self.assertEqual(other['cleared'],1)
        self.assertEqual(other['drawings'],1)


    def test_inner(self):
        from scripts import nine_core as core
        d = core.read(core.OUTPUT)
        self.assertEqual(d['sources'],core.sources())
        self.assertIsNone(d['actualClearance'])
        for k,row in d['groups'].items():
            r = replay.read(replay.OUTPUT)['groups'][k]['split']
            self.assertEqual(row['original'],row['retained']+row['unresolved'])
            self.assertEqual(row['original'],r['any']['drawings'])
            self.assertEqual(row['battery'],r['boxes']['4'])
            self.assertLessEqual(row['brakeCore'],r['onlyBrakes']+r['both'])
            self.assertEqual(row['retained'],row['inner']['any']['drawings'])
            for pair,count in row['inner']['pairs'].items():
                self.assertLessEqual(count,r['pairs'][pair])

    def test_coverage(self):
        d = replay.read(replay.OUTPUT)
        self.assertEqual(d['sources'],replay.sources())
        self.assertEqual(d['excluded'],[618,116])
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])
        for name,n in [('firstPaired',3224),('firstSingle',504),('secondSingle',4182)]:
            g = d['groups'][name]
            self.assertEqual((g['times'],g['drawings']),(n,13*n))
            self.assertEqual(g['split']['any']['drawings'],g['still']+g['cleared'])
            self.assertEqual(g['extra']['any']['drawings'],g['still']+g['added'])
            for k in replay.POSITIONS:
                row = g[k]
                self.assertEqual(len(row['channels']),4 if name=='firstPaired' else 2)
                self.assertEqual(row['any']['drawings'],row['onlyBrakes']+row['onlyPower']+row['both'])
                self.assertEqual(row['boxes']['4'],row['onlyPower']+row['both'])
                self.assertLessEqual(row['every'],min(row['channels'].values()))
                self.assertLessEqual(max(row['channels'].values()),row['any']['drawings'])
                self.assertEqual(sum(row['any']['byShape'].values()),row['any']['drawings'])
                self.assertLessEqual(row['any']['drawings'],g['drawings'])
