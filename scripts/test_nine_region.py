"""Reconstruct the retained mirrored component independently from grid cells."""
from collections import defaultdict
from hashlib import sha256
from itertools import product
import json
from math import prod
from pathlib import Path
from random import Random
import unittest

from scripts import nine_region as study

ROOT = Path(__file__).resolve().parents[1]


def archive(name):
    return json.loads((ROOT/'project'/name).read_bytes())


def free_cells(dims, blocked):
    nx, ny, nz = dims
    return {(x, y, z) for z, y, x in product(range(nz), range(ny), range(nx))
            if not (blocked >> (x+nx*(y+ny*z))) & 1}


def erode(cells, dims, neighbors, unknown):
    # Every shifted copy uses the original set. Missing neighbours outside
    # the grid also remove a cell, but the midplane is not a boundary.
    kept = cells.copy()
    nx, ny, nz = dims
    for dx, dy, dz in product((-1, 0, 1), repeat=3):
        if neighbors == 6 and abs(dx)+abs(dy)+abs(dz) != 1:
            continue
        shifted = {(x+dx, y+dy, z+dz) for x, y, z in cells}
        if not unknown:
            shifted.update((x, y, z) for x, y, z in kept
                           if not (0 <= x-dx < nx and 0 <= y-dy < ny and 0 <= z-dz < nz))
        kept.intersection_update(shifted)
    return kept


def component(nx, cells):
    """Group paired cells by joining their three preceding face neighbours."""
    parent = {}

    def root(p):
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    for p in sorted(cells):
        x, y, z = p
        if x >= nx//2 or (nx-1-x, y, z) not in cells:
            continue
        parent[p] = p
        for q in ((x-1, y, z), (x, y-1, z), (x, y, z-1)):
            if q in parent:
                parent[root(q)] = root(p)
    groups = defaultdict(list)
    for p in parent:
        groups[root(p)].append(list(p))
    return min(groups.values(), key=lambda g: (-len(g), g), default=[])


class Region(unittest.TestCase):
    def test_small_fields(self):
        rng = Random(632)
        for dims in ((4, 2, 1), (6, 4, 5), (8, 5, 3)):
            n = prod(dims)
            values = range(1 << n) if n == 8 else [0, (1 << n)-1]+[rng.getrandbits(n) for _ in range(36)]
            for bits in values:
                with self.subTest(dims=dims, bits=bits):
                    expected = component(dims[0], free_cells(dims, bits))
                    self.assertEqual(study.largest(dims, bits), expected)

    def test_tie_uses_coordinates_instead_of_flat_index(self):
        # The first pair in flat order lies at x=2. A diagonally touching
        # second pair starts at x=1, so it wins a lexicographic tie.
        dims = (6, 2, 2)
        bits = (1 << prod(dims))-1
        for x, y in ((2, 0), (1, 1)):
            for i, z in product((x, 5-x), range(2)):
                bits ^= 1 << (i+6*(y+2*z))
        self.assertEqual(study.largest(dims, bits), [[1, 1, 0], [1, 1, 1]])

    def test_archived_cells(self):
        prior = archive('nine-band-pair.json')
        field = archive('nine-direct-field.json')
        saved = archive('nine-region.json')
        for key in ('dims', 'offsets', 'stepMm', 'originMm'):
            self.assertEqual(saved[key], prior[key])
        for name, digest in saved['sources'].items():
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(), digest, name)
        self.assertIn('project/nine-direct-field.json', saved['sources'])
        dims = prior['dims']
        grid = archive('nine-free-frames.json')
        masks = {'guarded': grid['blockedHex'], 'surface': grid['surfaceHex'],
                 'direct': field['blockedHex']}
        self.assertEqual((saved['neighbors'], saved['unknown']), (6, True))
        unit = (prior['stepMm']/100)**3
        for name, mask in masks.items():
            bits = int(mask, 16)
            self.assertLessEqual(bits.bit_length(), prod(dims))
            cells = free_cells(dims, bits)
            case = saved['cases'][name]
            self.assertEqual(case['raw'], len(component(dims[0], cells)))
            self.assertAlmostEqual(case['rawL'], case['raw']*unit)
            for row, option in zip(case['rows'], product((6, 26), (False, True)), strict=True):
                self.assertEqual((row['neighbors'], row['unknown']), option)
                expected = component(dims[0], erode(cells, dims, *option))
                self.assertEqual(row['count'], len(expected))
                self.assertAlmostEqual(row['perSideL'], len(expected)*unit)
                if name == 'direct' and option == (6, True):
                    self.assertEqual(saved['cells'], expected)
                    self.assertAlmostEqual(saved['perSideL'], len(expected)*unit)
        for row, demand in zip(saved['comparisons'], grid['comparisons'], strict=True):
            for key in ('carriedM', 'basis', 'perSideL', 'cellsPerSide'):
                self.assertEqual(row[key], demand[key])
            self.assertEqual(row['roomCells'], len(saved['cells'])-demand['cellsPerSide'])
