"""Check the cross-clip rotation convention, marker pairing and schedule."""
import unittest
import json

import numpy as np
from scripts import torso_markers as study


class Torso(unittest.TestCase):
    def test_known_local_offset(self):
        a = study.basis(np.array([[0., 1., 0.], [0., 1., 1.], [-1., 2., 1.]]),
                        np.array([[1., 0., 0.], [1., .1, 0.], [1., -.1, 0.]]))
        offset = np.array([[1., 0., 0.], [0., .8, -.6], [0., .6, .8]])
        b = a @ offset
        fit = study.rotation(a.transpose(0, 2, 1) @ b)
        np.testing.assert_allclose(fit, offset, atol=1e-12)
        np.testing.assert_allclose(b @ fit.T, a, atol=1e-12)
        self.assertAlmostEqual(study.angular(a, b)['upDegrees']['median'], 36.86990, places=5)
        with self.assertRaises(ValueError):
            study.rotation(np.zeros((2, 3, 3)))
        with self.assertRaises(ValueError):
            study.basis(np.ones((2, 3)), np.ones((2, 3)))

    def test_recorded_angles(self):
        report = json.loads((study.ROOT/'project/torso-markers.json').read_bytes())
        self.assertEqual(report['sources'], study.hashes())
        self.assertEqual(sum(item['kept'] for item in report['schedule'].values()), 662)
        for name, details in report['angles'].items():
            self.assertNotEqual(details['offsetFrom'], name)
            self.assertIn(details['offsetFrom'], report['angles'])
            self.assertLess(details['adjusted']['frameDegrees']['median'], details['chest']['frameDegrees']['median'])
        self.assertEqual(report['angles']['01_02']['missing']['CLAV'], 1)
        self.assertGreater(report['angles']['01_04']['adjusted']['upDegrees']['p95'],
                           report['angles']['01_04']['chest']['upDegrees']['p95'])

    def test_sample_directions_when_available(self):
        try:
            import ezc3d  # noqa
        except ImportError:
            self.skipTest('Local recordings and ezc3d needed')
        if not all((study.ROOT/'tmp/pose-study'/f'{clip}.c3d').is_file() for clip in study.rig.source.PLAN['files']):
            self.skipTest('Local recordings unavailable')
        counts, angles, frames = study.samples()
        report = json.loads((study.ROOT/'project/torso-markers.json').read_bytes())
        self.assertEqual((counts, angles), (report['schedule'], report['angles']))
        for _, _, cases in frames:
            for case in cases.values():
                self.assertAlmostEqual(np.dot(case['torsoUp'], case['torsoRight']), 0, places=7)
                self.assertEqual(case['left'], cases['shoulders']['left'])
                self.assertEqual(case['right'], cases['shoulders']['right'])
