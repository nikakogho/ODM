"""Independent one-step neighbour and face-connectivity checks."""
from collections import Counter
from itertools import product
from math import ceil, prod
import unittest

from scripts import nine_free_margin as study


def retained(dims,blocked,neighbors,unknown):
    nx,ny,nz = dims
    free = set()
    for i in range(prod(dims)):
        if not blocked>>i & 1:
            z,rest = divmod(i,nx*ny)
            y,x = divmod(rest,nx)
            free.add((x,y,z))
    offsets = [(a,b,c) for a,b,c in product((-1,0,1),repeat=3)
               if neighbors==26 or abs(a)+abs(b)+abs(c)==1]
    def acceptable(x,y,z):
        if not (0<=x<nx and 0<=y<ny and 0<=z<nz):
            return not unknown
        return (x,y,z) in free
    return {(x,y,z) for x,y,z in free if all(acceptable(x+a,y+b,z+c) for a,b,c in offsets)}


def components(cells):
    # Merge along face-sharing edges only, even after a diagonal erosion.
    parent = {p:p for p in cells}
    def root(p):
        while parent[p]!=p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p
    for x,y,z in cells:
        for q in ((x+1,y,z),(x,y+1,z),(x,y,z+1)):
            if q in cells:
                parent[root(q)] = root((x,y,z))
    sizes = Counter(map(root,cells))
    return len(cells),max(sizes.values(),default=0),len(sizes)


class Margin(unittest.TestCase):
    def check_mask(self,dims,blocked):
        nx,ny,nz = dims
        for neighbors,unknown in product((6,26),(False,True)):
            free = retained(dims,blocked,neighbors,unknown)
            expected = ((1<<prod(dims))-1) ^ sum(1<<(x+nx*(y+ny*z)) for x,y,z in free)
            self.assertEqual(study.shrink(dims,blocked,neighbors,unknown),expected)

    def test_all_tiny_masks(self):
        for bits in range(256):
            self.check_mask([2,2,2],bits)

    def test_single_step_and_boundaries(self):
        dims = [6,5,4]
        for i in (0,5,6,29,30,44,59,60,119):
            self.check_mask(dims,1<<i)
        self.check_mask(dims,0)
        self.check_mask([1,3,4],1<<1)
        self.check_mask(dims,(1<<prod(dims))-1)
        # An interior point next to the x midplane eliminates its neighbour
        # across the centre, without propagating into that neighbour's neighbours.
        center = 2+6*(2+5*1)
        for n in (6,26):
            blocked = study.shrink(dims,1<<center,n,False)
            self.assertEqual(blocked.bit_count(),n+1)
            self.assertTrue(blocked>>(center+1) & 1)
            self.assertFalse(blocked>>(center+2) & 1)

    def test_bad_inputs(self):
        for dims,blocked,n,unknown in (([2,0,2],0,6,True),([2,2],0,6,True),([2,2,2],-1,6,True),
                                        ([2,2,2],256,6,True),([2,2,2],0,18,False),([2,2,2],0,6,1)):
            with self.assertRaises(ValueError):
                study.shrink(dims,blocked,n,unknown)

    def test_erosion_archive(self):
        report = study.read(study.OUTPUT)
        source = study.read('project/nine-free-frames.json')
        self.assertEqual(report['sources'],study.sources())
        dims = source['dims']
        nx = dims[0]
        unit = source['stepMm']**3/1e6
        self.assertEqual(report['original'],source['rows']['guarded'])
        self.assertEqual(report['gridPoses'],7912)
        for key in ('dims','stepMm','gridPoses'):
            self.assertEqual(report[key],source[key])
        for key in ('physicalTolerance','actualPacking','physicalFit'):
            self.assertIsNone(report[key])
        baseline = report['original']['mirrored']['largest']
        self.assertEqual(baseline,412)
        demands = [v for v in source['comparisons'] if v['carriedM']==10]
        catalog = min((v for v in demands if v['basis']!='ideal'),key=lambda v:v['perSideL'])
        ideal, = [v for v in demands if v['basis']=='ideal']
        self.assertEqual((report['catalogue'],report['ideal']),(catalog,ideal))
        self.assertEqual(ceil(catalog['perSideL']/unit),265)
        self.assertCountEqual([(r['neighbors'],r['unknown']) for r in report['rows']],
                              product((6,26),(False,True)))
        blocked = int(source['blockedHex'],16)
        for row in report['rows']:
            free = retained(dims,blocked,row['neighbors'],row['unknown'])
            allowed = sum(1<<(x+nx*(y+dims[1]*z)) for x,y,z in free)
            self.assertEqual(study.shrink(dims,blocked,row['neighbors'],row['unknown']) ^ allowed,
                             (1<<prod(dims))-1)
            left = {p for p in free if p[0]<nx//2}
            right = {(nx-1-x,y,z) for x,y,z in free if x>=nx//2}
            for name,points in (('left',left),('right',right),('mirrored',left & right)):
                count,largest,groups = components(points)
                stats = row[name]
                self.assertEqual((stats['free'],stats['largest'],stats['components']),(count,largest,groups))
                self.assertAlmostEqual(stats['freeL'],unit*count)
                self.assertAlmostEqual(stats['largestL'],unit*largest)
            clear = row['mirrored']['largest']
            self.assertAlmostEqual(row['retainedFraction'],clear/baseline)
            self.assertEqual(row['catalogueRoomCells'],clear-ceil(catalog['perSideL']/unit))
            self.assertEqual(row['idealRoomCells'],clear-ceil(ideal['perSideL']/unit))
            self.assertAlmostEqual(row['catalogueRoomMl'],1000*(clear*unit-catalog['perSideL']))
