"""Independent cutout, box and sampled distance checks for Euclidean insets."""
from hashlib import sha256
from itertools import product
from math import pi, prod
import unittest

from scripts import nine_trim_space as study


class TrimSpace(unittest.TestCase):
    def test_boxes_and_limits(self):
        for dims in ((1, 1, 1), (1, 2, 5), (4, 3, 2)):
            cells = list(product(*(range(n) for n in dims)))
            coeff = study.coefficients(cells)
            for t in (0, .25, .93, 1):
                self.assertAlmostEqual(study.volume(coeff, 2, t), prod(2*n-2*t for n in dims))
        for t in (-.001, 1.01):
            with self.assertRaises(ValueError):
                study.volume(coeff, 2, t)
        with self.assertRaises(ValueError):
            study.coefficients(cells+cells)

    def test_one_cut_corner(self):
        # Start with the inset outer box. Remove the missing cube and its
        # three offset slabs, three quarter-cylinder edges and octant ball.
        cells = list(product(range(2), repeat=3))[:-1]
        coeff = study.coefficients(cells)
        for t in (.1, .33, .5):
            q = 1-t
            removed = q**3+3*q*q*t+3*q*pi*t*t/4+pi*t**3/6
            self.assertAlmostEqual(study.volume(coeff, 1, t), (2*q)**3-removed)

    def test_intersecting_edges(self):
        # Directly sample distance to every missing unit cube in the
        # octants at the centre of a 2x2x2 box. At t=0.5 only that central
        # unit cube can survive the exterior walls. Fixtures exercise both
        # two and three overlapping cylinders at a reentrant corner.
        full = set(product(range(2), repeat=3))
        n = 72
        axis = [(i+.5)/n-.5 for i in range(n)]
        for missing in ({(1, 1, 0), (0, 1, 1)}, {(1, 1, 0), (0, 1, 1), (1, 0, 1)}):
            # Squared distances to the lower and upper intervals on each axis.
            distances = [(max(v, 0)**2, min(v, 0)**2) for v in axis]
            count = sum(all(x[i]+y[j]+z[k] >= .25 for i, j, k in missing)
                        for x, y, z in product(distances, repeat=3))
            coeff = study.coefficients(full-missing)
            self.assertAlmostEqual(study.volume(coeff, 1, .5), count/n**3, delta=.003)

    def test_trimmed_capacity(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d, study.report())
        for key, v in d['sources'].items():
            self.assertEqual(sha256((study.ROOT/key).read_bytes()).hexdigest(), v)
        old, new = d['rows']
        self.assertIsNone(old['crossingMm'])
        self.assertGreater(old['samples'][-1]['roomMl'], 0)
        a, b = new['crossingMm']
        self.assertTrue(6.2635 < a < b < 6.2636)
        target = d['perSideL']*1e6
        self.assertGreaterEqual(study.volume(new['coefficients'], d['stepMm'], a), target)
        self.assertLess(study.volume(new['coefficients'], d['stepMm'], b), target)
        for row, path in zip(d['rows'], (study.OLD, study.TRIM), strict=True):
            grid = study.read(path)
            cells = set(map(tuple, grid['cells']))
            # The initial derivative equals minus the exposed surface area.
            faces = sum((x+i, y+j, z+k) not in cells for x, y, z in cells
                        for i, j, k in product((-1, 0, 1), repeat=3) if abs(i)+abs(j)+abs(k) == 1)
            a0, a1, _, _ = row['coefficients']
            self.assertEqual((3*a0-a1)/4, faces)
            self.assertAlmostEqual(row['samples'][0]['litres'], len(cells)*grid['stepMm']**3/1e6)
            # Every centre connects to all face neighbours for t < h.
            todo = [next(iter(cells))]
            seen = set(todo)
            for x, y, z in todo:
                for p in ((x-1,y,z), (x+1,y,z), (x,y-1,z), (x,y+1,z), (x,y,z-1), (x,y,z+1)):
                    if p in cells and p not in seen:
                        todo.append(p)
                        seen.add(p)
            self.assertEqual(seen, cells)
        for k in ('actualPacking', 'minimumBendRadiusMm', 'requiredInsetMm', 'installedVolume',
                  'physicalFit', 'loadedMotion'):
            self.assertIsNone(d[k])
