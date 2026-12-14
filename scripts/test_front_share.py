"""Independent enumeration of the pairwise-relaxed front-cell problem."""
from itertools import combinations, product
import json
from random import Random
import unittest

from scripts.front_share import solve


def cell(pair, x, y, z, mm=(6, 8, 10), travel=(1, 1, 1)):
    low = [x, y, z]
    high = [a+b for a, b in zip(low, travel)]
    if not pair:
        high[0] = 0
    return dict(pair=pair, low=low, high=high, mm=mm)


def common_interiors(row):
    # Same inscribed box definition as the survivor screen, including both mirrors.
    axes = [(b, a+d) for a, b, d in zip(row['low'], row['high'], row['mm'])]
    if row['pair']:
        a, b = axes[0]
        return [axes, [(-b, -a), *axes[1:]]]
    w = row['mm'][0]/2
    return [[(-w, w), *axes[1:]]]


def overlap(a, b):
    return any(all(max(x, u) < min(y, v) for (x, y), (u, v) in zip(p, q))
               for p, q in product(common_interiors(a), common_interiors(b)))


def exhaustive(motors, singles, motor_cap, single_cap):
    caps = [motor_cap, single_cap, single_cap]
    keys = ('motor', 'controller', 'other')
    values = {subset: None for n in range(4) for subset in combinations(keys, n)}
    for chosen in product([None, *motors], [None, *singles], [None, *singles]):
        if any(overlap(a, b) for a, b in combinations(chosen, 2) if a and b):
            continue
        subset = tuple(k for k, r in zip(keys, chosen) if r)
        z = [r['high'][2] + r['mm'][2]/2 if r else cap for cap, r in zip(caps, chosen)]
        value = sum(w*d for w, d in zip((2.8, .8, 1.2), z))
        if values[subset] is None or value > values[subset]:
            values[subset] = value
    return values


class FrontShare(unittest.TestCase):
    def check(self, motors, singles, motor_cap=-13.5, single_cap=-27):
        expected = exhaustive(motors, singles, motor_cap, single_cap)
        actual = solve(motors, singles, motor_cap, single_cap)
        json.dumps(actual, allow_nan=False)
        self.assertEqual(len(actual['branches']), 8)
        self.assertEqual([tuple(r['front']) for r in actual['branches']], list(expected))
        for r in actual['branches']:
            value = expected[tuple(r['front'])]
            self.assertEqual(r['possible'], value is not None)
            if value is None:
                self.assertIsNone(r['bound'])
            else:
                self.assertAlmostEqual(r['bound'], value)
        self.assertEqual(actual['allThreePossible'], expected[('motor', 'controller', 'other')] is not None)
        self.assertAlmostEqual(actual['best'], max(v for v in expected.values() if v is not None))
        return actual

    def test_empty_and_caps(self):
        r = self.check([], [])
        self.assertLess(r['best'], 0)
        self.check([], [cell(False, 0, 0, 1)])
        self.check([cell(True, 0, 0, 1)], [])
        r = self.check([cell(True, 0, 0, 1)], [cell(False, 0, 0, 2)], 50, 60)
        self.assertEqual(r['best'], 260)

    def test_exact_touch_and_clipped_cells(self):
        # X can reach the single's half width. Two singles touch along y.
        singles = [cell(False, 0, y, 90) for y in (0, 7)]
        self.assertTrue(self.check([cell(True, 2, 4, 90)], singles)['allThreePossible'])
        self.assertFalse(self.check([cell(True, 2, 4, 90, travel=(.5, 1, 1))], singles)['allThreePossible'])
        self.assertFalse(self.check([cell(True, 3, 4, 90)], [singles[0], cell(False, 0, 6, 90)])['allThreePossible'])

    def test_z_only_and_weight_order(self):
        singles = [cell(False, 0, 0, z) for z in (29, 20)]
        r = self.check([cell(True, 0, 0, 11)], singles)
        self.assertTrue(r['allThreePossible'])
        self.assertAlmostEqual(r['best'], 2.8*17 + .8*26 + 1.2*35)

    def test_small_exhaustive(self):
        rng = Random(270)
        def draw(pair):
            return cell(pair, rng.randrange(6) if pair else 0, rng.randrange(-7, 9),
                        rng.randrange(15), tuple(rng.sample([6, 8, 10], 3)),
                        tuple(rng.choice([0, .5, 1]) for _ in range(3)))
        for _ in range(100):
            self.check([draw(True) for _ in range(rng.randrange(7))],
                       [draw(False) for _ in range(rng.randrange(8))],
                       rng.randrange(-20, 10), rng.randrange(-20, 10))

    def test_invalid_cells_rejected(self):
        for bad in (cell(True, 1, 0, 0), cell(False, 1, 0, 0), cell(False, 0, 0, 0, travel=(0, 2, 1))):
            with self.assertRaises(ValueError):
                solve([], [bad], 0, 0)


if __name__ == '__main__':
    unittest.main()
