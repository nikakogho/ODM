"""Check the nominal pack mass comparison against the original 2.5 kg allowance."""
from itertools import product
from math import cos, radians, sin
import unittest

from scripts import nine_pack as pack


class NinePack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pack.b.read(pack.OUTPUT)
        cls.control = pack.b.read(pack.load.OUTPUT)
        cls.spec = pack.b.read(pack.INPUT)
        cls.cases = {(r['kg'], r['profile']): r['model']
                     for r in pack.b.read('project/posture-path.json')['cases']}
        cls.keys = list(product((60, 90, 120), ('short', 'middle', 'tall'), (7., 8.46, 8.56)))
        cls.prior, cls.rows = [{(r['kg'], r['shape'], r['pairKg']): r for r in report['rows']}
                               for report in (cls.control, cls.data)]

    def test_sources_and_scope(self):
        self.assertEqual(self.data['sources'], pack.sources())
        self.assertEqual(set(self.data['sources']) - set(self.control['sources']),
                         {pack.INPUT, pack.load.OUTPUT, 'scripts/nine_pack.py'})
        for report, index in ((self.control, self.prior), (self.data, self.rows)):
            self.assertEqual(len(report['rows']), 27)
            self.assertCountEqual(index, self.keys)
            for field in ('loadedMotion', 'physicalFit', 'installedMass'):
                self.assertIsNone(report[field])
        self.assertIsNone(self.spec['measuredNetKg'])
        self.assertIsNone(self.spec['installedKg'])
        self.assertEqual(self.spec['priceChangeUsd'], 0)

    def test_upper_mass_and_first_moments(self):
        self.assertEqual(self.spec['featureLb'], 3.2)
        mass = 3.2 * .45359237
        for key in self.keys:
            kg, shape, pair = key
            row, old = self.rows[key], self.prior[key]
            self.assertAlmostEqual(row['packKg'], mass)
            self.assertAlmostEqual(row['gearKg'], 30 + (pair-7) + (mass-2.5))
            self.assertEqual(row['position'], old['position'])
            self.assertEqual(row['lowerKg'], old['lowerKg'])
            self.assertAlmostEqual(row['upperKg'], old['upperKg'] - 2.5 + mass)
            self.assertAlmostEqual(row['upperKg'] + row['lowerKg'], kg + row['gearKg'])
            # The box is 35.56 mm behind the retained plane, including its prior 10 mm shift.
            position = (.1992, -.19556 if shape == 'tall' else -.19056)
            for i, x in enumerate(position):
                self.assertAlmostEqual(row['packPosition'][i], x)
                unchanged = old['upperKg'] * old['upper'][i] - 2.5 * x
                self.assertAlmostEqual(row['upperKg'] * row['upper'][i] - mass * x,
                                       unchanged, places=11)

    def test_flat_margin(self):
        failed = {(60, 'short', 8.46), (60, 'short', 8.56)}
        self.assertEqual({k for k, r in self.prior.items() if r['stop']}, failed)
        self.assertEqual({k for k, r in self.rows.items() if r['heelMm'] < 3}, failed)
        for k in failed:
            self.assertEqual(self.prior[k]['stop'], 'flat start')
            self.assertLess(self.prior[k]['heelMm'], 0)
            self.assertTrue(2.2 < self.rows[k]['heelMm'] < 2.6)
        for key, row in self.rows.items():
            start = row['start']
            self.assertEqual(start['edge'], 'flat')
            self.assertEqual(start['rowsN'], [0., 0.])
            # With zero line and wall force, recover the whole-body centre
            # relative to the heel without the solver's pitch correction.
            heel = start['footZmm'][0] - start['comZmm']
            joint = heel - 1000*self.cases[key[:2]]['sole'][0][1]
            theta = radians(start['upperDeg'])
            y, z = row['upper']
            upper = joint + 1000*(sin(theta)*y + cos(theta)*z)
            centre = row['upperKg'] * upper / (row['kg'] + row['gearKg'])
            self.assertAlmostEqual(row['heelMm'], centre - heel, places=9)
            self.assertGreater(row['heelMm'], self.prior[key]['heelMm'])

    def test_static_sweep(self):
        self.assertEqual(self.data['steps'], 200)
        self.assertEqual(self.data['checks'], 27*201)
        for key, row in self.rows.items():
            self.assertIsNone(row['stop'])
            self.assertEqual(row['checked'], 201)
            for name, i in (('start', 0), ('quarter', 50), ('end', 200)):
                q = row[name]
                self.assertEqual(q['i'], i)
                self.assertAlmostEqual(q['groundN'], (1-i/200)*(row['kg']+row['gearKg'])*9.80665)
            forces = row['end']['rowsN']
            self.assertAlmostEqual(row['fullShare'], min(forces)/sum(forces))
            self.assertGreaterEqual(row['fullShare'], pack.b.MIN_SHARE)
            maxima = row['maxima']
            self.assertLess(max(maxima['linear'], maxima['angular']), 1e-6)
            self.assertTrue(0 < maxima['wallUtilization'] < 1)
        # The heel improvement does not imply a more even wall split.
        k = (120, 'middle', 7.)
        self.assertLess(self.rows[k]['fullShare'], self.prior[k]['fullShare'])
