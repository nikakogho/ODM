"""Independent cell components for the conditional exterior screen."""
from collections import Counter
from hashlib import sha256
from math import ceil,prod
from random import Random
import unittest

from scripts import nine_exterior as study


def labels(dims,cells):
    # Join each cell only to its three negative-axis neighbours.
    nx,ny,nz = dims
    parent = {i:i for i in cells}
    def root(i):
        while parent[i]!=i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in sorted(cells):
        for stride,width in ((1,nx),(nx,ny),(nx*ny,nz)):
            if i//stride%width and i-stride in cells:
                parent[root(i)] = root(i-stride)
    return {i:root(i) for i in cells}


def exterior(dims,blocked,surface):
    groups = labels(dims,{i for i in range(prod(dims)) if not surface>>i&1})
    marked = {group for i,group in groups.items() if not blocked>>i&1}
    return {i for i,group in groups.items() if group in marked}


class Exterior(unittest.TestCase):
    def test_independent_components(self):
        rng = Random(625)
        for dims in ((2,1,1),(4,2,3),(6,3,4),(8,5,2)):
            mask = (1<<prod(dims))-1
            for _ in range(20):
                wall = rng.getrandbits(prod(dims))
                blocked = wall | rng.getrandbits(prod(dims))
                expected = sum(1<<i for i in exterior(dims,blocked,wall))
                self.assertEqual(study.flood(dims,blocked,wall),expected)
            self.assertEqual(study.flood(dims,mask,0),0)
            self.assertEqual(study.flood(dims,0,0),mask)

    def test_faces_and_midplane(self):
        # Index 3 does not touch 4. Index 1 does touch 2 across the midplane.
        dims = (4,2,2)
        mask = (1<<16)-1
        for i,j in ((3,4),(7,8),(0,5),(0,13),(1,2),(0,4),(0,8)):
            want = (1<<i) | ((1<<j) if (i,j) in ((1,2),(0,4),(0,8)) else 0)
            self.assertEqual(study.flood(dims,mask^(1<<i),mask^(1<<i)^(1<<j)),want)

    def test_reject_invalid_masks(self):
        for a,b in ((-1,0),(0,1),(256,0),(1,2),(True,0)):
            with self.assertRaises(ValueError):
                study.flood((2,2,2),a,b)

    def test_field(self):
        old = study.read('project/nine-free-frames.json')
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        for path,pin in d['sources'].items():
            self.assertEqual(pin,sha256((study.ROOT/path).read_bytes()).hexdigest())
        self.assertEqual(d['gridPoses'],7912)
        self.assertEqual(d['dims'],old['dims'])
        self.assertEqual(d['stepMm'],old['stepMm'])
        dims = d['dims']
        nx,ny,nz = dims
        blocked,surface = int(old['blockedHex'],16),int(old['surfaceHex'],16)
        reached = exterior(dims,blocked,surface)
        self.assertEqual(sum(1<<i for i in reached),int(d['reachableHex'],16))
        self.assertEqual(d['seeds'],prod(dims)-blocked.bit_count())
        self.assertEqual(d['reached'],len(reached))
        self.assertEqual(d['recovered'],len(reached)-d['seeds'])
        self.assertEqual(d['unreached'],prod(dims)-len(reached)-surface.bit_count())
        left = {i for i in reached if i%nx<nx//2}
        right = {i+(nx-1-2*(i%nx)) for i in reached if i%nx>=nx//2}
        counts = {}
        unit = d['stepMm']**3/1e6
        for k,s in [('left',left),('right',right),('mirrored',left&right)]:
            c = Counter(labels(dims,s).values())
            counts[k] = max(c.values(),default=0)
            r = d['rows'][k]
            self.assertEqual((r['free'],r['largest'],r['components']),(len(s),counts[k],len(c)))
            self.assertAlmostEqual(r['freeL'],len(s)*unit)
            self.assertAlmostEqual(r['largestL'],counts[k]*unit)
        targets = [r for r in old['comparisons'] if r['carriedM']==32]
        self.assertTrue(targets)
        for earlier,row in zip(targets,d['comparisons'],strict=True):
            for k in ('basis','carriedM','perSideL','cellsPerSide'):
                self.assertEqual(row[k],earlier[k])
            need = ceil(row['perSideL']/unit)
            self.assertEqual(need,row['cellsPerSide'])
            self.assertEqual(row['mirroredRoomCells'],counts['mirrored']-need)
            self.assertEqual(row['separateRoomCells'],min(counts['left'],counts['right'])-need)
        for k in ('physicalFit','actualPacking','loadedMotion','exteriorConfirmed'):
            self.assertIsNone(d[k])
