import json
import unittest
import numpy as np

from scripts import torso_routes as study


class Routes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((study.ROOT/study.OUTPUT).read_bytes())

    def test_registration(self):
        shoulders = np.array([[[-2., 4., 0.]], [[2., 4., 0.]]])
        turn = np.array([[0., 0., -1.],[0.,1.,0.],[1.,0.,0.]])
        actual = study.basis(np.stack([shoulders, shoulders@turn]))
        np.testing.assert_allclose(actual, np.stack([np.eye(3), turn.T]))
        np.testing.assert_allclose(shoulders@turn@actual[1], shoulders)

    def test_drawing(self):
        self.assertEqual(self.report['sources'], study.sources())
        for detail in ('drawing32','drawing64'):
            for case in self.report[detail].values():
                self.assertEqual(case['scenes'], 221)
                self.assertEqual(len(case['routes']), 14)
                r = case['routes']['backShoulderDirect']
                self.assertEqual(r['byPose'], {'elbows-high': 13})
                self.assertEqual(r['insideWall'], 13)
                self.assertEqual(r['parts']['arms'], 13)
                self.assertEqual(case['routes']['waist']['any'], 5)
                for row in case['routes'].values():
                    self.assertEqual(sum(row['byPose'].values()), row['any'])
                    self.assertGreater(row['insideWall'], 0)
                    self.assertLessEqual(row['insideWall'], case['insideWall'])

    def test_motion(self):
        prior = json.loads((study.ROOT/study.study.OUTPUT).read_bytes())
        for kg, retained, near in [('60', 77, 0), ('120', 84, 3)]:
            m = self.report['motion'][kg]
            self.assertEqual(m['elbows']['inWaistWindows'], 304)
            self.assertEqual(m['elbows']['retained'], retained)
            self.assertEqual(m['elbows']['near50'], near)
            self.assertEqual(m['routes']['backShoulderDirect']['frames'][1], near)
            self.assertEqual(set(m['routes']), set(self.report['drawing64'][kg]['routes']))
            before = prior['disjoint']['cases'][kg]
            self.assertEqual(m['routes']['waist']['beforeFilter'], before['linked']['rows'][-1]['frames'][1])
            self.assertLessEqual(m['frames'], before['reference']['frames'])
            for row in m['routes'].values():
                self.assertLessEqual(row['frames'][1], row['beforeFilter'])
                self.assertEqual(sum(row['byClip'].values()), row['windows'][1])
                self.assertTrue(max(row['arms'], row['head'], row['trunk']) <= row['frames'][1]
                                <= row['arms']+row['head']+row['trunk'])
                for key in ('frames','windows'):
                    self.assertEqual(sorted(row[key]), row[key])
                    self.assertLessEqual(row[key][-1], m[key])
