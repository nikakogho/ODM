"""Checks of necessary free cores for translated boxes inside the sampled grid."""
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product
from math import prod
from random import Random
import unittest

from scripts import nine_map_bound as study


@lru_cache(maxsize=8)
def outer_intervals(dims):
    """Each pair of outer grid lines gives a limiting width.

    A box approaching both lines from inside must contain all cells except
    its first and last layers. Encode these mandatory layers as bit sets.
    """
    axes = []
    for axis,n in enumerate(dims):
        slices = [0]*n
        stride = prod(dims[:axis])
        for i in range(prod(dims)):
            slices[i//stride % n] |= 1 << i
        axes.append([(b-a,sum(slices[a+1:b-1])) for a,b in combinations(range(n+1),2)])
    return axes


def upper(dims,blocked):
    occupied = sum(1 << i for i in blocked)
    xx,yy,zz = outer_intervals(tuple(dims))
    depths = sorted(zz, reverse=True)
    best = 0
    for (x,a),(y,b) in product(xx,yy):
        area = x*y
        if area*dims[2] <= best:
            continue
        column = occupied & a & b
        for z,c in depths:
            if area*z <= best:
                break
            if not column & c:
                best = area*z
                break
    return best


def opening(dims,lengths,corner):
    nx,ny,nz = dims
    spans = [range(n-size,n) if corner else range(size) for n,size in zip(dims,lengths,strict=True)]
    free = {x+nx*(y+ny*z) for x,y,z in product(*spans)}
    return sorted(set(range(nx*ny*nz))-free)


def clear_core(dims,blocked,core):
    nx,ny,_ = dims
    offsets = [x+nx*(y+ny*z) for x,y,z in product(*map(range,core))]
    occupied = set(blocked)
    starts = [range(n-k+1) for n,k in zip(dims,core,strict=True)]
    for x,y,z in product(*starts):
        origin = x+nx*(y+ny*z)
        if all(origin+j not in occupied for j in offsets):
            return True
    return False


class Bound(unittest.TestCase):
    def test_independent_outer_intervals(self):
        rng = Random(570)
        for dims in ([1,4,3],[4,3,2],[3,3,3],[5,5,5],[4,6,5],[6,7,8]):
            n = prod(dims)
            for count in (0,1,2,n//10,n//4,n//2,n-1,n):
                blocked = rng.sample(range(n),count)
                with self.subTest(dims=dims,count=count):
                    self.assertEqual(study.bound(dims,blocked)['maxCells'], upper(dims,blocked))

    def test_no_complete_cell_in_one_direction(self):
        # With every cell excluded, a slab can still approach two layers in depth.
        for dims in ([7,5,4],[4,7,5],[5,4,7],[1,8,4]):
            blocked = list(range(prod(dims)))
            answer = study.bound(dims,blocked)
            self.assertEqual(answer['maxCells'], min(2,min(dims))*prod(dims)//min(dims))

    def test_core_size_is_necessary_in_each_axis(self):
        for dims,cube,wide in (([16,12,8],[5,5,5],[11,5,2]),([32,24,16],[11,11,11],[23,11,5])):
            for core,key in ((cube,'cubePossible'),(wide,'widePossible')):
                for corner in (False,True):
                    blocked = opening(dims,core,corner)
                    with self.subTest(dims=dims,key=key,corner=corner):
                        self.assertIs(study.bound(dims,blocked)[key], True)
                        puncture = (prod(dims)-1 if corner else 0)
                        self.assertIs(study.bound(dims,sorted([*blocked,puncture]))[key], False)
                for axis in range(3):
                    narrower = core.copy()
                    narrower[axis] -= 1
                    with self.subTest(dims=dims,key=key,axis=axis):
                        self.assertIs(study.bound(dims,opening(dims,narrower,True))[key], False)
            rotated = [wide[1],wide[0],wide[2]]
            self.assertIs(study.bound(dims,opening(dims,rotated,False))['widePossible'], False)

    def test_pooled_masks(self):
        report = study.read('project/nine-map-transfer.json')
        dims = report['dims']
        for row in report['rows']:
            blocked = row['pooled']['blocked']
            expected = dict(maxCells=upper(dims,blocked),cubePossible=clear_core(dims,blocked,[5,5,5]),
                            widePossible=clear_core(dims,blocked,[11,5,2]))
            self.assertEqual(study.bound(dims,blocked), expected)

    def test_refined_open_tube_union(self):
        report = study.read(study.OUTPUT)
        dims = [32,24,16]
        row, = [r for r in report['rows'] if r['dims']==dims and r['cohort']=='combined'
                and r['mask']=='openTube']
        # Independent union of both open surface meshes in the nine source batches.
        mask = int(row['blockedHex'],16)
        digest = sha256(format(mask,'x').encode()).hexdigest()
        self.assertEqual(digest, 'ff99b4ad860ee2ce86572bafcce766d9a151d71307b2b942931ba35e582d30cd')
        blocked = [i for i in range(prod(dims)) if mask & (1 << i)]
        self.assertEqual(len(blocked), 9109)
        self.assertEqual(row['maxCells'], upper(dims,blocked))
        self.assertEqual(row['maxCells'], 1536)
        self.assertEqual(row['cubePossible'], clear_core(dims,blocked,[11,11,11]))
        self.assertEqual(row['widePossible'], clear_core(dims,blocked,[23,11,5]))
        litres = study.read('project/nine-elevation.json')['reserveL']
        self.assertAlmostEqual(row['maxLitres'], row['maxCells']*litres/12**3, places=10)

    def test_refinement_and_cohort_nesting(self):
        report = study.read(study.OUTPUT)
        self.assertEqual(report['sources'], study.sources())
        self.assertEqual(len(report['rows']), 14)
        self.assertEqual(report['stepMm'], 2*report['refinedStepMm'])
        for key in ('physicalFit','continuousSweep','arbitraryOrientation'):
            self.assertIsNone(report[key])
        masks = {}
        for row in report['rows']:
            dims = tuple(row['dims'])
            mask = int(row['blockedHex'],16)
            self.assertLess(mask, 1 << prod(dims))
            masks[row['cohort'],dims,row['mask']] = mask
        for cohort in ('original','combined'):
            coarse = (16,12,8)
            fine = (32,24,16)
            body = masks[cohort,fine,'openTube']
            self.assertEqual(body, masks[cohort,fine,'open28'] | masks[cohort,fine,'open56'])
            surface = masks[cohort,fine,'surface']
            self.assertEqual(surface & body, body)
            parent = set()
            for i in range(prod(fine)):
                if surface & (1 << i):
                    z,r = divmod(i,32*24)
                    y,x = divmod(r,32)
                    parent.add(x//2+16*(y//2+12*(z//2)))
            self.assertEqual(masks[cohort,coarse,'surface'], sum(1<<i for i in parent))
            for dims in (coarse,fine):
                guard = masks[cohort,dims,'guarded']
                self.assertEqual(guard | masks[cohort,dims,'surface'], guard)
        for (_,dims,name),mask in masks.items():
            self.assertEqual(mask & masks['combined',dims,name], mask)
