"""Offline checks of the lateral hold sensitivity against both archived controls."""
import json
from math import fsum
from pathlib import Path
import unittest

from scripts import nine_lateral_split as study


ROOT = Path(__file__).resolve().parents[1]


def saved(name):
    return json.loads((ROOT / 'project' / (name + '.json')).read_bytes())


class LateralSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / study.OUTPUT).read_bytes())
        cls.rows = cls.data['rows']
        cls.short, cls.tall = saved('nine-short-stock'), saved('nine-stock-motion')
        cls.tall_floor = saved('nine-light-landing')['rows']

    def test_archive(self):
        self.assertEqual(self.data['sources'], study.sources())
        self.assertIsNone(self.data['dynamicBalance'])
        self.assertCountEqual([(r['shape'], r['kg'], r['dt']) for r in self.rows],
                              [(s, k, dt) for s, k in (('short', 60), ('tall', 120))
                               for dt in (.00025, .0005)])
        for row in self.rows:
            short = row['shape'] == 'short'
            experiment = self.short if short else self.tall
            actual, = [a for a in experiment['rows'] if a['dt'] == row['dt']]
            old, = [a for a in experiment['control'] if a['dt'] == row['dt']]
            floor = actual['landing'] if short else next(
                a for a in self.tall_floor if a['dt'] == row['dt'])
            self.assertEqual(row['rawHash'], actual['rawHash'])
            self.assertEqual(row['rawHash'], floor['rawHash'])
            self.assertEqual(row['floorHash'], floor['floorHash'])
            first = row['firstContact']
            low = row['minimumTransferWall']
            self.assertEqual(first['s'], floor['firstTick']*row['dt'])
            self.assertGreater(first['footN'], 0)
            self.assertTrue(22 <= low['s'] < 23)
            self.assertEqual(low['wallN'], floor['support'][0]['minWallN'])
            for event in (first, low):
                self.assertIsNone(event['sideBalance'])
            self.assertEqual((actual['order'], actual['stepMm'], actual['planeMm']),
                             ('LBD', 10, 155 if short else 160))
            self.assertEqual(actual['availableEachM'], 5)
            self.assertEqual(row['gearKg'], actual['gearKg'])
            self.assertAlmostEqual(row['gearKg'], 27.231495584)
            body = actual['body']
            self.assertAlmostEqual(body['movingKg'], row['gearKg'] + row['kg'])
            self.assertAlmostEqual(old['body']['lowerKg'] - body['lowerKg'], 3.28)
            self.assertAlmostEqual(body['upperKg'], old['body']['upperKg'])
            self.assertEqual(body['upperCentre'][0], 0)
            self.assertEqual(body['lowerCentre'][0], 0)
            for key in ('upperCentre', 'upperInertia'):
                for a, b in zip(body[key], old['body'][key], strict=True):
                    self.assertAlmostEqual(a, b, places=11)

    def test_first_moment(self):
        boxes = saved('nine-boxes')['layouts']['flat']['items']
        electronics = {b['key']: b['kg'][0] for b in saved('packed-layout')['rows'][0]['items']
                       if b['key'] in ('controller', 'other')}
        # Row changes only affect the two coordinates perpendicular to x.
        audit = saved('nine-lateral')['boxes']
        terms = []
        for box, item in zip(boxes, audit, strict=True):
            key, x = box['key'], box['centre'][0]
            self.assertEqual((key, x), (item['key'], item['xMm']))
            if key in electronics:
                self.assertEqual(electronics[key], item['kg'])
                terms.append(electronics[key] * x)
        self.assertEqual(len(terms), 2)
        for key in ('limiter', 'drive', 'power', 'brake'):
            self.assertAlmostEqual(fsum(b['kg']*b['xMm'] for b in audit if b['key'] == key), 0.)
        self.assertAlmostEqual(fsum(terms), 65.8)
        self.assertAlmostEqual(self.data['lateralKgMm'], fsum(terms))

    def test_mirrored_geometry(self):
        endpoints = saved('entry-inputs')['endpoints']
        # Midpoint reference and archived 110 mm lateral shift on each side.
        width = fsum(p['geometry']['right_eye_lower_local_m'][0] -
                     p['geometry']['left_eye_lower_local_m'][0] for p in endpoints.values()) / 2
        self.assertAlmostEqual(self.data['eyeHalfM'], width/2 + .110, places=10)
        ends = saved('high-start')['rows'][0]['ends']
        self.assertAlmostEqual(self.data['anchorHalfM'], (ends[1][0]-ends[0][0])/2, places=10)
        self.assertAlmostEqual(self.data['wallHalfM'], saved('wide-contact')['plan']['halfWidthM'])

    def test_top_sample(self):
        # Saved 12 s samples from the hash-matched ascent trace. No interpolation
        # between ticks or assumption that all velocities are exactly zero.
        expected = {
            (60, .00025): (118.22461194, 433.26166164, 504.96991846),
            (60, .00050): (118.22461061, 433.26166170, 504.96991801),
            (120,.00025): (209.71337803, 732.37249981, 505.01820942),
            (120,.00050): (209.71338523, 732.37254710, 505.01820755),
        }
        for row in self.rows:
            h = row['hold']
            self.assertEqual((h['s'], h['footN']), (12., 0.))
            for key, value in zip(('wallN', 'pullN', 'gapMm'),
                                  expected[row['kg'], row['dt']], strict=True):
                self.assertAlmostEqual(h[key], value, places=6)
            for field in ('speed', 'lowerRate'):
                self.assertTrue(0 < abs(h[field]) < 1e-6)
            self.assertAlmostEqual(h['weightN'], 9.80665 * (row['gearKg'] + row['kg']))

    def test_force_and_moment_residuals(self):
        eye, anchor = self.data['eyeHalfM'], self.data['anchorHalfM']
        for row in self.rows:
            cases = sorted(row['cases'], key=lambda c: c['momentKgMm'])
            self.assertEqual(len(cases), 3)
            weight = row['hold']['weightN']
            for c, sign in zip(cases, (-1, 0, 1), strict=True):
                self.assertAlmostEqual(c['momentKgMm'], sign*65.8)
                self.assertAlmostEqual(c['gravityNm'], -sign*9.80665*.0658)
                difference = c['requiredVerticalDifferenceN']
                left, right = (weight-difference)/2, (weight+difference)/2
                self.assertTrue(left > 0 and right > 0)
                self.assertIsNone(c['translatedEquilibrium'])
                self.assertEqual(c['fixedPullPairN'], [row['hold']['pullN']]*2)
                self.assertEqual(c['fixedResidualNm'], c['gravityNm'])
                for actual, expected in zip(c['projectedVerticalN'], (left, right), strict=True):
                    self.assertAlmostEqual(actual, expected)
                self.assertAlmostEqual(eye*right-eye*left+c['gravityNm'], 0., places=10)
                # With common vertical separation the summed lateral force
                # vanishes exactly when this weighted offset sum vanishes.
                def residual(shift):
                    return right*(anchor-eye-shift) + left*(eye-anchor-shift)
                self.assertEqual(c['fixedAligned'], sign == 0)
                self.assertEqual(abs(residual(0.)) < 1e-9, sign == 0)
                self.assertAlmostEqual(residual(c['necessaryShiftMm']/1000), 0., places=10)
            for field in ('requiredVerticalDifferenceN', 'necessaryShiftMm'):
                self.assertAlmostEqual(cases[0][field], -cases[2][field])
                self.assertAlmostEqual(cases[1][field], 0.)

    def test_nonnegative_wall_reactions_and_yaw(self):
        eye, contact = self.data['eyeHalfM'], self.data['wallHalfM']
        for row in self.rows:
            h = row['hold']
            wall, weak = h['wallN'], h['weakRowN']
            for c in row['cases']:
                points = c['projectedWeakStrongN']
                self.assertEqual([len(pair) for pair in points], [2, 2])
                self.assertTrue(all(v >= 0 for pair in points for v in pair))
                for pair, load in zip(points, (weak, wall-weak), strict=True):
                    self.assertAlmostEqual(fsum(pair), load, places=10)
                left, right = c['projectedWallN']
                for side, expected in zip(zip(*points), (left, right), strict=True):
                    self.assertAlmostEqual(fsum(side), expected, places=10)
                lv, rv = c['projectedVerticalN']
                self.assertAlmostEqual(contact*(right-left),
                                       eye*(rv-lv)*wall/(rv+lv), places=10)

    def test_unilateral_limit(self):
        h = self.rows[0]['hold']
        args = [self.data[k] for k in ('eyeHalfM', 'anchorHalfM', 'wallHalfM')]
        for sign in (-1, 1):
            with self.assertRaisesRegex(ValueError, 'unilateral'):
                study.split(h, h['weightN']/9.80665, sign*1e6, *args)


if __name__ == '__main__':
    unittest.main()
