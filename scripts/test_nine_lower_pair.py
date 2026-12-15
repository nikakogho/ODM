"""Independent whole-cell checks for equal-mass, opposite-centre storage pairs."""
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
import json
from math import prod
from pathlib import Path
from random import Random
import unittest

from scripts import nine_lower_pair as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def cells(dims,lo,hi):
    nx,ny,_ = dims
    axes = [range(a,b) for a,b in zip(lo,hi,strict=True)]
    return {x+nx*(y+ny*z) for x,y,z in product(*axes)}


@lru_cache(maxsize=12)
def tiny_boxes(dims,right):
    # Enumerate every interval in each axis. Use the complete Cartesian
    # product, without pruning by centre, volume or the opposite side.
    nx,ny,nz = dims
    axes = [range(nx//2,nx+1) if right else range(nx//2+1),range(ny+1),range(nz+1)]
    candidates = []
    for spans in product(*(combinations(axis,2) for axis in axes)):
        lo,hi = zip(*spans)
        center = tuple((a+b)/2 for a,b in spans)
        candidates.append((center,cells(dims,lo,hi)))
    return candidates


def brute(dims,blocked):
    groups = [[(c,len(v)) for c,v in tiny_boxes(tuple(dims),right) if not blocked.intersection(v)]
              for right in (False,True)]
    best = 0
    for a,b in product(*groups):
        if all(x+y==n for x,y,n in zip(a[0],b[0],dims,strict=True)):
            best = max(best,min(a[1],b[1]))
    return best


def possible(dims,blocked,minimum):
    """Test a given threshold by intersecting whole 3D sets of box origins.

    Reflect the positive half through the centre to put both on one grid.
    An empty border after each row and layer prevents bit shifts wrapping.
    Even and odd lengths put centres on different half-cell lattices.
    """
    nx,ny,nz = dims
    half = nx//2
    sy,sz = half+1,(half+1)*(ny+1)
    final = nx*ny*nz-1

    def runs(mask,stride):
        length = 1
        while mask:
            yield length,mask
            mask &= mask>>stride
            length += 1

    def centers(reverse):
        free = 0
        for z,y,x in product(range(nz),range(ny),range(half)):
            index = x+nx*(y+ny*z)
            if (final-index if reverse else index) not in blocked:
                free |= 1<<(x+sy*y+sz*z)
        result = [0]*8
        for a,line in runs(free,1):
            for b,sheet in runs(line,sy):
                for c,box in runs(sheet,sz):
                    if a*b*c>=minimum:
                        parity = (a%2)*4+(b%2)*2+c%2
                        result[parity] |= box<<(a//2+sy*(b//2)+sz*(c//2))
        return result

    return any(a&b for a,b in zip(centers(False),centers(True),strict=True))


class Pair(unittest.TestCase):
    def witness(self,dims,blocked,result):
        count = result['sideCells']
        self.assertIs(type(count),int)
        if count==0:
            self.assertEqual(result['boxes'],[])
            return
        self.assertGreater(count,0)
        left,right = sorted(result['boxes'],key=lambda v:v['lo'][0])
        self.assertLessEqual(left['hi'][0],dims[0]//2)
        self.assertGreaterEqual(right['lo'][0],dims[0]//2)
        for box in (left,right):
            for lo,hi,n in zip(box['lo'],box['hi'],dims,strict=True):
                self.assertTrue(type(lo) is int and type(hi) is int and 0<=lo<hi<=n)
            occupied = cells(dims,box['lo'],box['hi'])
            self.assertEqual(len(occupied),box['cells'])
            self.assertTrue(occupied.isdisjoint(blocked))
        for i,n in enumerate(dims):
            self.assertEqual(sum(v['lo'][i]+v['hi'][i] for v in (left,right)),2*n)
        self.assertEqual(count,min(left['cells'],right['cells']))

    def compare(self,dims,blocked):
        before = set(blocked)
        result = study.solve(list(dims),blocked)
        self.assertEqual(blocked,before)
        self.assertEqual(result['sideCells'],brute(dims,before))
        self.witness(dims,before,result)
        n = result['sideCells']
        if n:
            self.assertTrue(possible(dims,before,n))
        self.assertFalse(possible(dims,before,n+1))
        return result['sideCells']

    def test_all_two_cell_axis_masks(self):
        for mask in range(256):
            with self.subTest(mask=mask):
                self.compare([2,2,2],{i for i in range(8) if mask>>i&1})

    def test_rectangular_grids(self):
        random = Random(593)
        for dims in ([4,2,2],[2,4,4],[4,4,2],[6,2,4],[4,4,4]):
            n = prod(dims)
            self.assertEqual(self.compare(dims,set()),n//2)
            for count in (1,n//5,n//2,n-2,n):
                for _ in range(3):
                    with self.subTest(dims=dims,count=count):
                        self.compare(dims,set(random.sample(range(n),count)))

    def test_crossed_shapes_gain_over_reflection(self):
        # The two open rectangles have perpendicular long axes. A mirrored
        # shape has only two cells per side, but the pair can use all six.
        dims = [4,4,4]
        left = cells(dims,[0,0,1],[2,3,2])
        right = cells(dims,[2,2,1],[4,3,4])
        self.assertEqual(len(left.intersection({63-i for i in right})),2)
        self.assertEqual(self.compare(dims,set(range(64))-left-right),6)

    def test_unequal_boxes_are_limited_by_the_smaller_side(self):
        dims = [4,4,6]
        left = cells(dims,[0,0,1],[2,3,4])
        right = cells(dims,[2,2,1],[4,3,6])
        blocked = set(range(prod(dims)))-left-right
        self.assertEqual(self.compare(dims,blocked),10)
        result = study.solve(dims,blocked)
        self.assertCountEqual([b['cells'] for b in result['boxes']],[18,10])

    def test_offset_half_cell_and_missing_partner(self):
        dims = [4,4,4]
        free = {0,62}
        self.assertEqual(self.compare(dims,set(range(64))-free),0)
        self.assertEqual(self.compare(dims,set(range(64))-{0,63}),1)

    def test_invalid_grid_or_cell(self):
        for dims,blocked in [([3,4,2],set()),([2,0,2],set()),([2,2,2],{-1}),
                             ([2,2,2],{8}),([2,2,2],{True}),([2,2,2],{1.5})]:
            with self.assertRaises(ValueError):
                study.solve(dims,blocked)

    def test_published_pairs(self):
        grid = read('nine-lower-map')
        data = read('nine-lower-pair')
        self.assertEqual(data['dims'],grid['dims'])
        self.assertEqual(data['stepMm'],grid['stepMm'])
        self.assertEqual([2*v for v in grid['offsets']],[-n for n in grid['dims']])
        for field in ('physicalFit','loadedMotion'):
            self.assertIsNone(data[field])
        self.assertTrue({'project/nine-lower-map.json','project/nine-stock-scope.json',
                         'scripts/nine_lower_pair.py'}<=data['sources'].keys())
        for path,digest in data['sources'].items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),digest,path)
        rows = {(r['shape'],r['mask']):r for r in data['rows']}
        self.assertEqual(len(rows),len(data['rows']))
        self.assertCountEqual(rows,[(r['shape'],r['mask']) for r in grid['rows']])
        dims = grid['dims']
        for original in grid['rows']:
            key = original['shape'],original['mask']
            with self.subTest(key=key):
                bitmap = int(original['blockedHex'],16)
                self.assertTrue(0<=bitmap<1<<prod(dims))
                occupied = {i for i in range(prod(dims)) if bitmap>>i&1}
                r = rows[key]
                self.witness(dims,occupied,r)
                # Feasible witness above and no placement of one more
                # cell per side establish the integer optimum.
                self.assertFalse(possible(dims,occupied,r['sideCells']+1))
                count = 2*r['sideCells']
                self.assertLessEqual(original['reflected']['cells'],count)
                self.assertLessEqual(count,original['independent']['cells'])
                self.assertEqual(original['reflected']['litres'],r['reflectedL'])
                litres = count*grid['stepMm']**3*1e-6
                self.assertAlmostEqual(litres,r['balancedL'],places=10)
                for need,check in zip(read('nine-stock-scope')['rows'],r['sampled'],strict=True):
                    ideal,*labels = need['sampledL']
                    self.assertEqual(check['carriedM'],need['carriedM'])
                    self.assertIs(check['ideal'],ideal<=litres)
                    self.assertEqual(check['labels'],sum(v<=litres for v in labels))


if __name__=='__main__':
    unittest.main()
