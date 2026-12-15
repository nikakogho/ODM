"""Independent static checks using a small archived posture, without a motion replay."""
from dataclasses import replace
from itertools import product
from math import cos, sin
import unittest
from unittest.mock import patch

from scripts import nine_load as load


class NineLoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = load.b.read('project/posture-path.json')['cases']
        cls.control, = [r for r in cases if (r['kg'], r['profile']) == (60, 'tall')]
        cls.base = load.p.pitch.Model(**cls.control['model'])
        cls.position = load.brake_position('tall')

    def test_positions_and_cases(self):
        jobs = load.jobs(None)
        shapes = {'short': .155, 'middle': .155, 'tall': .160}
        self.assertCountEqual([(kg, s) for _, kg, s, *_ in jobs], product((60, 90, 120), shapes))
        for _, _, shape, pairs, _ in jobs:
            self.assertEqual(pairs, [7., 8.46, 8.56])
            y, z = load.brake_position(shape)
            self.assertAlmostEqual(y, .3534)
            self.assertAlmostEqual(z, -shapes[shape] - .02745)

    def test_control(self):
        m = load.with_mass(self.base, self.position, 0.)
        self.assertEqual(m.upper, self.base.upper)
        result = load.sweep(self.base, m, None)
        self.assertIsNone(result['stop'])
        self.assertEqual(result['checked'], 201)
        for key in ('firstBoth', 'firstEdge', 'edge'):
            self.assertEqual(result['trace'][key], self.control['summary'][key])
        for key in ('start', 'quarter', 'end'):
            row = result[key]
            saved, = [q for q in self.control['samples'] if q['i'] == row['i']]
            for field in ('groundN', 'tiltDeg', 'upperDeg'):
                self.assertAlmostEqual(row[field], saved[field], places=8)

    def test_moments_about_lower_centre(self):
        # Sum the upper torso and added pair separately, bypassing the solver's
        # centre correction. Exercise both edges even away from equilibrium.
        base = self.base
        a, u = base.flat + .002, .13
        def z(v, angle):
            return sin(angle)*v[0] + cos(angle)*v[1]
        def y(v):
            return cos(a)*v[0] - sin(a)*v[1]
        for extra in (1.46, 1.56):
            m = load.with_mass(base, self.position, extra)
            total = base.kg + 30 + extra
            self.assertEqual(m.kg, base.kg)
            self.assertAlmostEqual(total - m.upperMass, base.kg + 30 - base.upperMass)
            first = sum(mass*(z(base.lower, a) + z(v, u))
                        for mass, v in [(base.upperMass, base.upper), (extra, self.position)])
            for f, edge in product((0., .25, .995, 1.), (0, 1)):
                q = m.solve(a, f, edge, upper=u)
                ground = total*base.gravity*(1-f)
                moment = first*base.gravity - total*base.gravity*f*z(base.eye, a)
                moment += sum(n*(y(base.eye)-y(tip)) for n, tip in zip(q['rows'], base.tips))
                self.assertAlmostEqual(q['centre'], first/total, places=12)
                self.assertAlmostEqual(q['ground'], ground)
                self.assertAlmostEqual(q['pitch'], moment - ground*q['contact'])
                if ground:
                    self.assertAlmostEqual(q['required'], moment/ground)
                else:
                    self.assertIsNone(q['required'])

    def test_invalid_credit_and_lost_start(self):
        with self.assertRaisesRegex(ValueError, 'credit'):
            load.with_mass(self.base, self.position, -.01)
        m = load.with_mass(self.base, self.position, 1.56)
        shifted = replace(m, sole=[(y, z+.1) for y, z in m.sole])
        result = load.sweep(self.base, shifted, None)
        self.assertEqual((result['stop'], result['checked'], result['stopAt']), ('flat start', 0, 0))

    def test_first_failed_step(self):
        m = load.with_mass(self.base, self.position, 1.46)
        first = m.balance(0.)
        with patch.object(m, 'balance', side_effect=[first, dict(first, pitch=1.)]):
            result = load.sweep(self.base, m, None)
        self.assertEqual((result['stop'], result['checked']), ('joint or moment', 1))
        self.assertAlmostEqual(result['stopAt'], .005)
        self.assertIsNone(result['trace'])

    def test_revised_frame_results(self):
        data = load.b.read(load.OUTPUT)
        self.assertEqual(data['sources'], load.sources())
        for key in ('loadedMotion', 'physicalFit', 'installedMass'):
            self.assertIsNone(data[key])
        rows = {(r['kg'], r['shape'], r['pairKg']): r for r in data['rows']}
        self.assertEqual(len(rows), len(data['rows']))
        self.assertEqual(len(rows), 27)
        self.assertEqual(data['checks'], 25*201)
        for _, kg, shape, pairs, old in load.jobs(None):
            control = rows[kg, shape, 7.]
            self.assertAlmostEqual(control['heelMm'], old['heelMm'])
            self.assertAlmostEqual(control['fullShare'], old['fullShare'])
            for pair in pairs:
                r = rows[kg, shape, pair]
                self.assertAlmostEqual(r['gearKg'], 30 + pair - 7)
                self.assertAlmostEqual(r['lowerKg'], .55*kg + 7.01 + old['frameKg'])
                self.assertAlmostEqual(r['lowerKg'] + r['upperKg'], kg + r['gearKg'])
                for u, u0, box in zip(r['upper'], control['upper'], load.brake_position(shape), strict=True):
                    self.assertAlmostEqual(u*r['upperKg'] - u0*control['upperKg'], (pair-7)*box)
                if (kg, shape) == (60, 'short') and pair > 7:
                    self.assertEqual((r['stop'], r['checked'], r['stopAt']), ('flat start', 0, 0))
                    self.assertLess(r['heelMm'], 0)
                    self.assertIsNone(r['fullShare'])
                    continue
                self.assertIsNone(r['stop'])
                self.assertEqual(r['checked'], 201)
                self.assertGreater(r['heelMm'], 0)
                self.assertAlmostEqual(r['quarter']['groundN'], .75*(kg+r['gearKg'])*9.80665)
                self.assertEqual(r['end']['groundN'], 0)
                self.assertIsNone(r['end']['pressureMm'])
                forces = r['end']['rowsN']
                self.assertAlmostEqual(r['fullShare'], min(forces)/sum(forces))
                self.assertLess(max(r['maxima']['linear'], r['maxima']['angular']), 1e-7)
