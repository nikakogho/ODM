"""Independent controls for pairs of boxes around the lower target."""
from itertools import combinations, product
from math import prod
from random import Random
import unittest

from scripts.nine_lower_map_solver import solve


MODES = ('reflected','lateral','independent')
SHAPES = ('short','middle','tall')
MASKS = ('guarded','surface','openTube')


def cells(dims,box):
    nx,ny,_ = dims
    spans = [range(a,b) for a,b in zip(box['lo'],box['hi'],strict=True)]
    return {x+nx*(y+ny*z) for x,y,z in product(*spans)}


def brute(dims,blocked):
    """Exhaustively enumerate the two half-domains before matching opposite cells."""
    blocked = set(blocked)
    mid = dims[0]//2
    halves = []
    for start in (0,mid):
        lines = [range(start,start+mid+1),range(dims[1]+1),range(dims[2]+1)]
        candidates = []
        for bounds in product(*(combinations(axis,2) for axis in lines)):
            lo,hi = zip(*bounds)
            box = dict(lo=list(lo),hi=list(hi),cells=prod(b-a for a,b in bounds))
            occupied = cells(dims,box)
            if occupied.isdisjoint(blocked):
                candidates.append((box,frozenset(occupied)))
        halves.append(sorted(candidates,key=lambda p:(-p[0]['cells'],p[0]['lo'],p[0]['hi'])))
    left,right = halves
    lookup = {occupied:box for box,occupied in right}
    out = dict(reflected=[],lateral=[],independent=[side[0][0] for side in halves if side])
    for a,occupied in left:
        # With x fastest, reversing all grid indices reflects all three axes.
        opposite = frozenset(prod(dims)-1-i for i in occupied)
        if opposite not in lookup:
            continue
        pair = [a,lookup[opposite]]
        if not out['reflected']:
            out['reflected'] = pair
        if all(a[k][1:]==pair[1][k][1:] for k in ('lo','hi')):
            out['lateral'] = pair
            break
    return out


def maxima(dims,blocked):
    """Check every box size at all possible origins in parallel with integer bit sets."""
    nx,ny,nz = dims
    row = (1<<nx)-1
    plane = (1<<(nx*ny))-1
    domain = (1<<prod(dims))-1
    low = (domain//row)*((1<<(nx//2))-1)
    last_y = (domain//plane)*(row<<(nx*(ny-1)))
    free = domain ^ blocked
    reverse = int(f'{free:0{prod(dims)}b}'[::-1],2)

    def largest(origins,centred=False):
        best = 0
        # x cannot wrap because every allowed set occupies just one half.
        for w in range(1,nx//2+1):
            if not origins:
                break
            strip = origins
            for h in range(1,ny+1):
                if not strip:
                    break
                slab = strip
                if centred:
                    centre_y = (domain//plane)*(row<<(nx*((ny-h)//2)))
                    slab &= centre_y if (ny-h)%2==0 else 0
                for d in range(1,nz+1):
                    if not slab:
                        break
                    if not centred or ((nz-d)%2==0 and slab & (plane<<(nx*ny*((nz-d)//2)))):
                        best = max(best,w*h*d)
                    slab &= slab>>(nx*ny)
                strip &= (strip>>nx) & ~last_y
            origins &= origins>>1
        return best

    return dict(reflected=2*largest(low & free & reverse),
                lateral=2*largest(low & free & reverse,True),
                independent=largest(low & free)+largest(free & ~low))


class Solver(unittest.TestCase):
    def check_grid(self,dims,blocked):
        actual = solve(dims,blocked,12.5)
        sizes = maxima(dims,sum(1<<i for i in blocked))
        for key,pair in brute(dims,blocked).items():
            size = sum(b['cells'] for b in pair)
            self.assertEqual(sizes[key],size)
            self.assertEqual(actual[key]['boxes'],pair)
            self.assertEqual(actual[key]['cells'],size)
            self.assertAlmostEqual(actual[key]['litres'],size*12.5**3/1e6)

    def test_every_tiny_mask(self):
        for bits in range(256):
            with self.subTest(bits=bits):
                self.check_grid([2,2,2],[i for i in range(8) if bits & (1<<i)])

    def test_odd_and_even_cross_sections(self):
        rng = Random(588)
        for dims in ([2,1,1],[4,3,5],[6,4,3],[8,5,4]):
            n = prod(dims)
            for count in sorted({0,1,n//8,n//2,n-1,n}):
                with self.subTest(dims=dims,count=count):
                    self.check_grid(dims,rng.sample(range(n),count))

    def test_invalid_grids(self):
        for dims,blocked,step in (([3,2,2],[],1),([0,2,3],[],1),([2,2,2],[2,2],1),
                                  ([2,2,2],[8],1),([2,2,2],[-1],1),([2,2,2],[],0),
                                  ([2,2,2],[],float('inf'))):
            with self.assertRaises(ValueError):
                solve(dims,blocked,step)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts import nine_lower_map as study
        cls.report = study.read(study.OUTPUT)
        cls.rows = {(r['shape'],r['mask']):r for r in cls.report['rows']}
        cls.masks = {key:int(r['blockedHex'],16) for key,r in cls.rows.items()}

    def test_reference(self):
        from scripts import nine_lower_map as study
        self.assertEqual(self.report['sources'],study.sources())
        self.assertEqual(self.report['dims'],[48,24,24])
        self.assertEqual(self.report['offsets'],[-24,-12,-12])
        self.assertEqual(self.report['stepMm'],study.read('project/nine-map-bound.json')['refinedStepMm'])
        prior = study.read('project/nine-lower-match.json')['rows']
        self.assertCountEqual([(r['shape'],r['kg']) for r in prior],product(SHAPES,(60,90,120)))
        for r in prior:
            self.assertEqual(self.report['originMm'],[0,*(round(v,3) for v in r['preMm'])])
        for label in ('installedVolume','actualMassCentre','continuousClearance','physicalFit'):
            self.assertIsNone(self.report[label])

    def test_added_frames(self):
        from scripts import nine_lower_map as study
        first = study.read('project/nine-box-frames.json')
        trim = study.read('project/nine-box-trim.json')
        hits = {(first['found']['clip'],i) for r in first['window']['rows'] for i,_ in r['bodyHits']}
        hits.add((trim['found']['clip'],trim['found']['frame']))
        self.assertCountEqual([(r['clip'],r['frame']) for r in self.report['additional']],hits)
        self.assertEqual(self.report['poses'],730+len(hits))
        self.assertEqual(self.report['largestCoveredL'],trim['largestCoveredL'])

    def test_masks(self):
        self.assertEqual(len(self.report['rows']),12)
        self.assertCountEqual(self.rows,product((*SHAPES,'common'),MASKS))
        for mask in MASKS:
            a,b,c = (self.masks[s,mask] for s in SHAPES)
            self.assertEqual(self.masks['common',mask], a|b|c)
        for shape in (*SHAPES,'common'):
            guard,surface,body = (self.masks[shape,k] for k in MASKS)
            self.assertTrue(0 <= guard < 1<<prod(self.report['dims']))
            self.assertEqual(guard & surface,surface)
            self.assertEqual(surface & body,body)
            for k in MASKS:
                row = self.rows[shape,k]
                self.assertEqual(row['freeCells'],prod(self.report['dims'])-self.masks[shape,k].bit_count())
                for mode in MODES:
                    self.assertLessEqual(self.rows['common',k][mode]['cells'],row[mode]['cells'])
        views = self.report['byMesh']
        self.assertCountEqual([(r['shape'],r['mesh']) for r in views],product(SHAPES,(28,56)))
        for view in views:
            self.assertLessEqual(view['first730'],view['blocked']['guarded'])
            for k in MASKS:
                key = view['shape'],k
                self.assertLessEqual(view['blocked'][k],self.masks[key].bit_count())
                self.assertGreaterEqual(view['reflectedCells'][k],self.rows[key]['reflected']['cells'])

    def test_maxima_and_centres(self):
        dims = self.report['dims']
        for key,row in self.rows.items():
            mask = self.masks[key]
            sizes = maxima(dims,mask)
            for mode in MODES:
                with self.subTest(key=key,mode=mode):
                    result = row[mode]
                    boxes = result['boxes']
                    self.assertEqual(result['cells'],sizes[mode])
                    self.assertAlmostEqual(result['litres'],sizes[mode]*self.report['stepMm']**3/1e6)
                    sides = []
                    for b in boxes:
                        for a,h,n in zip(b['lo'],b['hi'],dims,strict=True):
                            self.assertTrue(0<=a<h<=n)
                        self.assertTrue(b['hi'][0]<=dims[0]//2 or b['lo'][0]>=dims[0]//2)
                        sides.append(b['hi'][0]<=dims[0]//2)
                        occupied = cells(dims,b)
                        self.assertEqual(b['cells'],len(occupied))
                        self.assertFalse(any(mask>>i & 1 for i in occupied))
                    self.assertEqual(sides,sorted(set(sides),reverse=True))
                    self.assertEqual(sum(b['cells'] for b in boxes),sizes[mode])
                    if mode!='independent' and boxes:
                        left,right = boxes
                        self.assertEqual(left['cells'],right['cells'])
                        for k,n in enumerate(dims):
                            self.assertEqual(left['lo'][k]+right['hi'][k],n)
                            self.assertEqual(left['hi'][k]+right['lo'][k],n)
                        if mode=='lateral':
                            self.assertEqual(left['lo'][1:],right['lo'][1:])
