import json
import unittest

from scripts import contact_inverse as model


class InverseTests(unittest.TestCase):
    def test_signed_split_with_translation(self):
        for y in (-12., 0., 1.25):
            points = [(0., y, 5.), (0., y+2, 5.)]
            for target in (-.1, 0., .2, 1., 1.2):
                fraction, err, dx, yaw = model.split(points, (0., y+2*target, 5.), 330.)
                self.assertAlmostEqual(fraction, target)
                self.assertLess(err, 1e-10)
                self.assertEqual((dx, yaw), (0., 0.))

    def test_lateral_mismatch_is_separate(self):
        pitch, err, dx, yaw = model.split([(0., 0., 0.), (0., 1., 0.)], (.1, .5, 0.), 200.)
        self.assertEqual((pitch, err, dx, yaw), (.5, 0., .1, 20.))

    def test_invalid_support_state(self):
        for height, n in ((0, 10), (-1, 10), (1, 0), (1, -2)):
            with self.assertRaises(ValueError):
                model.split([(0., 0., 0.), (0., height, 0.)], (0., .2, 0.), n)

    def test_reproduce_archive(self):
        report = model.report()
        self.assertEqual(json.loads((model.STUDY / 'inverse.json').read_bytes()), report)
        self.assertTrue(report['compression_pass'] and report['all_above_margin'])
        self.assertEqual(sum(r['n'] for r in report['cases']), 3697)
        worst = min(report['cases'], key=lambda r: r['minimum_share'])
        self.assertEqual((worst['kg'], worst['limiting_row'], worst['limiting_s']), (120, 'lower', 1.14))
        self.assertAlmostEqual(worst['minimum_share'], .1511249605)
        self.assertGreater(worst['max_yaw_error_Nm'], 0)
        self.assertLess(worst['max_lateral_m'], 1.14e-7)
