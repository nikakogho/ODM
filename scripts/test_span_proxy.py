"""Offline checks for the arm overlay. Uses only committed files."""
import json
import math
import unittest

from scripts import span_proxy as proxy


class Controls(unittest.TestCase):
    def check(self, line):
        return proxy.check_line(line, (0., 0., 0.), (1., 0., 0., 0.),
                                ((0., 0., 0.), (.1, .36, .1)))

    def test_interior_and_parallel_segment(self):
        crossing = self.check([(-1., 0., .03), (1., 0., .03)])
        self.assertAlmostEqual(crossing['gap_m'], -.07)
        self.assertEqual(crossing['status'], 'inside')
        self.assertAlmostEqual(crossing['line_fraction'], .5)
        parallel = self.check([(.1, -1., 0.), (.1, 1., 0.)])
        self.assertEqual(parallel['status'], 'unresolved')
        self.assertEqual(proxy.classify(proxy.EPS), 'unresolved')
        self.assertEqual(proxy.classify(-proxy.EPS), 'unresolved')

    def test_capsule_end_and_finite_line(self):
        end = self.check([(0., .4, -1.), (0., .4, 1.)])
        self.assertAlmostEqual(end['gap_m'], .04)
        self.assertEqual(end['status'], 'outside')
        short = self.check([(-.5, 0., 0.), (-.2, 0., 0.)])
        self.assertAlmostEqual(short['gap_m'], .1)
        self.assertEqual(short['line_fraction'], 1.)

    def test_incompatible_registration_stops(self):
        movie = json.loads(proxy.DATA.read_bytes())
        arms, joint = proxy.registration(movie)
        frame = movie['runs'][0]['frames'][0]
        with self.assertRaises(ValueError):
            proxy.displayed(frame, 'left', arms, [0., .32, 0.])
        with self.assertRaises(ValueError):
            proxy.registration(dict(movie, quaternions='world to local'))
        with self.assertRaises(ValueError):
            proxy.displayed(dict(frame, upper_q=[1., 1., 0., 0.]), 'left', arms, joint)


class SavedOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.movie = json.loads(proxy.DATA.read_bytes())
        cls.result = json.loads(proxy.PLAN.with_name('summary.json').read_bytes())
        cls.arms, cls.joint = proxy.registration(cls.movie)

    def test_sources_and_counts(self):
        self.assertEqual(proxy.hashes(), self.result['hashes'])
        self.assertEqual(self.result['inside'], 7394)
        self.assertEqual(self.result['line_frames'], 7394)
        self.assertTrue(self.result['reuse_falsified'])
        self.assertLess(self.result['maximum_rounding_difference_m'], proxy.EPS)
        self.assertLess(self.result['maximum_legacy_difference_m'], 1e-10)
        self.assertEqual([(r['kg'], r['side']) for r in self.result['runs']],
                         [(kg, side) for kg in range(60, 121, 10) for side in proxy.SIDES])

    def test_centre_plane_witness_in_world_coordinates(self):
        # Independent point inside each capsule. No nearest-segment calculation.
        V = proxy.V
        for row in self.result['runs']:
            run, = [r for r in self.movie['runs'] if r['person_kg'] == row['kg']]
            side = row['side']
            centre, half = self.arms[side]
            n = len(run['frames'])
            self.assertEqual(row['counts'], dict(inside=n, outside=0, unresolved=0))
            self.assertEqual(n, row['frames'])
            self.assertEqual(n, row['plane_witnesses'])
            for f in run['frames']:
                q = V.quat_normalize(f['upper_q'])
                origin = V.add(f['upper'], V.rotate(q, centre))
                normal = V.rotate(q, (0., 1., 0.))
                a = f[side+'_eye']
                d = V.sub(f[side+'_anchor'], a)
                t = V.dot(normal, V.sub(origin, a))/V.dot(normal, d)
                self.assertTrue(0 < t < 1)
                point = V.add(a, V.scale(d, t))
                self.assertLess(math.dist(point, origin), half[0]-proxy.EPS)

    def test_reproduce_initial_and_extreme_samples_from_display(self):
        for row in self.result['runs']:
            run, = [r for r in self.movie['runs'] if r['person_kg'] == row['kg']]
            for key in ('initial', 'minimum', 'maximum'):
                sample = row[key]
                f = run['frames'][sample['index']]
                actual = proxy.displayed(f, row['side'], self.arms, self.joint)
                self.assertEqual(f['t'], sample['t_s'])
                self.assertAlmostEqual(actual['gap_m'], sample['gap_m'], delta=proxy.EPS)
                self.assertEqual(actual['status'], sample['status'])


if __name__ == '__main__':
    unittest.main()
