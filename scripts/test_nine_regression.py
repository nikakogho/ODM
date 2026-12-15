"""Regression controls, channel accounting and deliberate newly affected surfaces."""
from copy import deepcopy
from itertools import product
import unittest

from scripts import nine_regression as study


class Pairing(unittest.TestCase):
    def setUp(self):
        self.motion = study.motion
        self.shape = self.motion.IDS[0]
        self.data = {(p,n):[[dict(body=[],harness=[]) for _ in self.motion.MODES] for i in range(4)]
                     for p,n in product(self.motion.IDS,self.motion.GRIDS)}
        self.saved = study.read(study.check.OUTPUT)['firstSingle']

    def test_new_hits(self):
        # First paired group has two times, then a second waist estimate at those same times.
        new = deepcopy(self.data)
        for grid in self.motion.GRIDS:
            new[self.shape,grid][3][0]['body'] = [[1,'Chest'],[2,'Chest']]
        new[self.shape,56][1][1]['harness'] = [[3,'Waist']]
        saved = deepcopy(self.saved)
        for mode in self.motion.MODES:
            for k in ('base','back10'):
                saved[mode][k]['channels'].update({'four-28':0,'four-56':0})
        result = study.compare(self.data,new,[12,15],[0,2],saved)
        self.assertEqual(result['newEither'],1)
        flat = result['layouts']['flat']
        self.assertEqual(flat['new'],1)
        self.assertEqual(flat['channels']['four-28']['drawings'],1)
        self.assertEqual(len(flat['channels']['four-56']['pairs']),2)
        self.assertEqual(flat['channels']['three-28']['drawings'],0)
        self.assertEqual(result['layouts']['stack']['channels']['three-56']['drawings'],1)

    def test_selection_and_control(self):
        new = deepcopy(self.data)
        new[self.shape,28][0][0]['body'] = [[0,'Other']]
        self.assertEqual(study.compare(self.data,new,[78],[3],self.saved)['newEither'],0)
        with self.assertRaisesRegex(ValueError,'Changed results'):
            study.compare(new,self.data,[78],[0],self.saved)

    def test_archive(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(sum(d['incomplete'].values()),734)
        self.assertIsNone(d['loadedMotion'])
        self.assertIsNone(d['fitVerified'])
        for k,times,old in [('firstPaired',3224,165),('firstSingle',504,0),('secondSingle',4182,127)]:
            group = d['groups'][k]
            self.assertEqual((group['times'],group['drawings']),(times,13*times))
            self.assertEqual(group['original'],old)
            self.assertEqual(group['cleared'],old)
            self.assertEqual(group['previouslyClear'],times*13-old)
            self.assertEqual(group['newEither'],0)
            for mode in self.motion.MODES:
                row = group['layouts'][mode]
                self.assertEqual(len(row['channels']),4 if k=='firstPaired' else 2)
                self.assertLessEqual(row['new'],group['newEither'])
                for channel in row['channels'].values():
                    self.assertLessEqual(channel['drawings'],row['new'])
                    self.assertLessEqual(channel['drawings'],sum(channel['pairs'].values()))
