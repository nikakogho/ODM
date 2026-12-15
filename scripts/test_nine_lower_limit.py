"""Independent fractional checks on the published lower-grid exclusions."""
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
import json
from math import prod
from pathlib import Path
from random import Random
import unittest

from scripts import nine_lower_limit as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


@lru_cache(maxsize=8)
def fractional_boxes(dims,scale,side):
    """All positive boxes on a rational lattice. Check complete cells only."""
    nx,ny,nz = dims
    width = nx*scale//2
    boundaries = (range(side*width,(side+1)*width+1),range(ny*scale+1),range(nz*scale+1))
    candidates = []
    for spans in product(*(combinations(b,2) for b in boundaries)):
        inside = [range((a+scale-1)//scale,b//scale) for a,b in spans]
        occupied = sum(1<<(x+nx*(y+ny*z)) for x,y,z in product(*inside))
        center = tuple(a+b for a,b in spans)
        volume = prod(b-a for a,b in spans)
        candidates.append((occupied,center,volume))
    return candidates


def sampled_maximum(dims,blocked,scale):
    # Use integer arithmetic up to the final conversion to cell volumes.
    mask = sum(1<<i for i in blocked)
    left = {}
    for required,center,volume in fractional_boxes(dims,scale,0):
        if not required&mask:
            left[center] = max(left.get(center,0),volume)
    best = 0
    for required,center,volume in fractional_boxes(dims,scale,1):
        if not required&mask and volume>best:
            opposite = tuple(2*scale*d-c for d,c in zip(dims,center,strict=True))
            best = max(best,min(volume,left.get(opposite,0)))
    return best/scale**3


def independent_bound(dims,blocked):
    """Enumerate 3D core sizes and all legal origins via shifted bitmaps.

    Each set bit is a valid lower corner. Empty separators between rows and
    layers ensure that a bit shift never connects across a grid boundary.
    """
    nx,ny,nz = dims
    half = nx//2
    sy,sz = half+1,(half+1)*(ny+1)
    slab = max(min(2,d)*half*ny*nz//d for d in (half,ny,nz))

    def runs(bits,stride):
        length = 1
        while bits:
            yield length,bits
            bits &= bits>>stride
            length += 1

    def candidates(offset):
        cells = 0
        for z,y,x in product(range(nz),range(ny),range(half)):
            if offset+x+nx*(y+ny*z) not in blocked:
                cells |= 1<<(x+sy*y+sz*z)
        best = {}
        for w,line in runs(cells,1):
            for h,sheet in runs(line,sy):
                for d,origins in runs(sheet,sz):
                    if (w+2)*(h+2)*(d+2)<=slab:
                        continue
                    while origins:
                        index = origins.bit_length()-1
                        origins ^= 1<<index
                        z,rem = divmod(index,sz)
                        y,x = divmod(rem,sy)
                        a = w+(x>0)+(x+w<half)
                        b = h+(y>0)+(y+h<ny)
                        c = d+(z>0)+(z+d<nz)
                        if a*b*c>slab:
                            key = (2*(x+offset)+w,2*y+h,2*z+d)
                            best[key] = max(best.get(key,0),a*b*c)
        return best

    left,right = candidates(0),candidates(half)
    upper = slab
    for (x,y,z),limit in left.items():
        # Opposing doubled core centres sum to twice the axis dimension,
        # with at most one integer unit of discrepancy per coordinate.
        if limit>upper:
            for a,b,c in product((-1,0,1),repeat=3):
                other = right.get((2*nx-x+a,2*ny-y+b,2*nz-z+c),0)
                upper = max(upper,min(other,limit))
    return upper


class FractionalLimit(unittest.TestCase):
    def test_missing_core_slabs(self):
        for dims in ((2,4,4),(6,4,4),(8,6,3),(8,3,6),(8,6,6)):
            total = prod(dims)
            blocked = set(range(total))
            thin = min(dims[0]//2,*dims[1:])
            self.assertEqual(study.bound(list(dims),blocked),total//2*min(2,thin)//thin)
            self.assertEqual(study.bound(list(dims),set()),total//2)

    def test_rational_placements(self):
        rng = Random(595)
        for dims,scale in [((6,3,3),2),((6,4,4),2),((8,3,4),2),((6,3,3),3)]:
            total = prod(dims)
            for count in (0,1,total//10,total//4,total//2,total):
                with self.subTest(dims=dims,scale=scale,count=count):
                    blocked = set(rng.sample(range(total),count))
                    limit = study.bound(list(dims),blocked)
                    self.assertEqual(limit,independent_bound(dims,blocked))
                    self.assertGreaterEqual(limit,sampled_maximum(dims,blocked,scale))
                    self.assertLessEqual(limit,total//2)

    def test_pins_and_scope(self):
        d = read('nine-lower-limit')
        self.assertTrue({'scripts/nine_lower_limit.py','project/nine-lower-pair.json',
                         'project/nine-stock-scope.json','project/nine-lower-map.json'}<=d['sources'].keys())
        for path,digest in d['sources'].items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),digest,path)
        for key in ('physicalFit','loadedMotion','attainableVolume'):
            self.assertIsNone(d[key])

    def test_archived_projection(self):
        d = read('nine-lower-limit')
        grid = read('nine-lower-map')
        prior = read('nine-lower-pair')
        demand, = [v for v in read('nine-stock-scope')['rows'] if v['carriedM']==32]
        estimates = demand['sampledL'][1:]
        self.assertEqual(d['minimumLabel32L'],min(estimates))
        self.assertEqual(d['dims'],grid['dims'])
        self.assertEqual(d['stepMm'],grid['stepMm'])
        self.assertCountEqual([r['shape'] for r in d['rows']],['short','middle','tall','common'])
        masks = {}
        for r in d['rows']:
            shape = r['shape']
            def body(rows):
                row, = [s for s in rows if s['shape']==shape and s['mask']=='openTube']
                return row
            mask = int(body(grid['rows'])['blockedHex'],16)
            self.assertTrue(0<=mask<1<<prod(d['dims']))
            masks[shape] = mask
            blocked = {i for i in range(mask.bit_length()) if mask>>i&1}
            bound = independent_bound(d['dims'],blocked)
            self.assertEqual(bound,r['sideMaxCells'],shape)
            self.assertGreaterEqual(bound,body(prior['rows'])['sideCells'])
            litres = 2*bound*(d['stepMm']/100)**3
            self.assertAlmostEqual(litres,r['combinedMaxL'],places=10)
            self.assertEqual(sum(v>litres for v in estimates),r['excluded32'])
        self.assertEqual(masks['common'],masks['short']|masks['middle']|masks['tall'])


if __name__=='__main__':
    unittest.main()
