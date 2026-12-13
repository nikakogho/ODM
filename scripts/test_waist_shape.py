"""Offline synthetic and aggregate checks for the virtual waist comparison."""
from fractions import Fraction
import hashlib
import itertools
import json
import unittest

from scripts import waist_shape as model


class WaistShapeTests(unittest.TestCase):
    def test_equal_proportions(self):
        row = model.compare([(100, 50), (300, 150), (500, 250)])
        self.assertEqual(row["minimax"]["ratio"], .5)
        self.assertEqual(row["minimax"]["maximumMm"], 0)
        self.assertEqual(row["minimax"], row["meanOptimal"])

    def test_per_record_scale_is_best(self):
        for w, d, r in [(300, 200, Fraction(3, 4)), (330, 330, Fraction(4, 5))]:
            width = (w+d)/(1+r)
            error = abs(d-r*w)/(1+r)
            self.assertEqual(width-w, d-width*r)
            self.assertEqual(abs(width-w), error)
            for delta in (-10, -1, 1, 10):
                self.assertGreater(max(abs(width+delta-w), abs((width+delta)*r-d)), error)

    def test_pair_enumeration_and_boundary(self):
        grid = list(itertools.product((10, 20, 35), repeat=2))
        for points in itertools.product(grid, repeat=3):
            q, bound = model.minimax(points)
            direct = max(Fraction(abs(d*u-e*w), w+d+u+e)
                         for (w, d), (u, e) in itertools.combinations(points, 2))
            self.assertEqual(bound, direct)
            self.assertEqual(model.interval(points, bound), (q, q))
            lo, hi = model.interval(points, bound-Fraction(1, 1000))
            self.assertGreater(lo, hi)

    def test_mean_optimal_among_breakpoints(self):
        points = [(100, 80), (200, 100), (180, 155), (190, 110)]
        candidates = [Fraction(d, w+d) for w, d in points]
        def cost(q):
            return sum(abs(d-(w+d)*q) for w, d in points)
        self.assertEqual(cost(model.weighted_median(points)), min(map(cost, candidates)))
        self.assertEqual(model.weighted_median([(30, 10), (10, 30)]), Fraction(1, 4))

    def test_invalid_measurements(self):
        for points in ([], [(0, 5)], [(5, -1)], [(100, 1.2)]):
            with self.assertRaises(ValueError):
                model.compare(points)

    def test_aggregate_only(self):
        data = json.loads((model.PROTOCOL.parent / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(data["protocolSha256"], hashlib.sha256(
            model.PROTOCOL.read_text(encoding="utf-8").encode()).hexdigest())
        self.assertEqual([s["sha256"] for s in data["sources"]],
                         [digest for _, digest in model.FILES.values()])
        self.assertEqual(data["n"], sum(s["included_n"] for s in data["sources"]))
        self.assertEqual(data["n"], 5428)
        a, b = data["minimax"], data["meanOptimal"]
        self.assertLess(a["maximumMm"], b["maximumMm"])
        self.assertGreater(a["meanMm"], b["meanMm"])
        self.assertEqual(data["verified"]["pairBoundMm"], a["maximumMm"])
        self.assertEqual(data["independent"]["maximumMm"], 0)
