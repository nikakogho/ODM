"""Independently verify per-shape translation bounds using the published bitmaps."""
from hashlib import sha256
from itertools import product
import json
from math import prod
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHAPES = ('short','middle','tall')
MASKS = ('openTube','guarded')
DIMS = (32,24,16)


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def check_rectangles(blocked):
    """For every depth interval enumerate maximal free rectangles by histogram.

    A core of whole cells can approach an extra partial layer at each end
    unless that end already touches a boundary of the search field.
    """
    nx,ny,nz = DIMS
    whole = 0
    # No complete cell in one direction allows a slab up to two cells thick.
    upper = 2*nx*ny
    cube = wide = False

    def extent(a,b,n):
        return (b-a)+(a>0)+(b<n)

    for first in range(nz):
        open_column = [True]*(nx*ny)
        for z in range(first,nz):
            layer = blocked>>(nx*ny*z)
            heights = [0]*nx
            for y in range(ny):
                for x in range(nx):
                    i = nx*y+x
                    if layer & (1<<i):
                        open_column[i] = False
                    heights[x] = heights[x]+1 if open_column[i] else 0
                stack = []
                for x,h in enumerate([*heights,0]):
                    start = x
                    while stack and stack[-1][1]>h:
                        start,rows = stack.pop()
                        width,depth = x-start,z+1-first
                        whole = max(whole,width*rows*depth)
                        expanded = extent(start,x,nx)*extent(y+1-rows,y+1,ny)*extent(first,z+1,nz)
                        upper = max(upper,expanded)
                        cube |= min(width,rows,depth)>=11
                        wide |= width>=23 and rows>=11 and depth>=5
                    if h and (not stack or stack[-1][1]<h):
                        stack.append((start,h))
    return whole,upper,cube,wide


class MapAdjust(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read('nine-map-adjust')
        cls.shared = read('nine-map-bound')
        cls.rows = {(r['shape'],r['mask']):r for r in cls.data['rows']}

    def test_sources_and_scope(self):
        data = self.data
        pins = data['sources']
        self.assertIn('scripts/nine_map_adjust.py',pins)
        self.assertIn('project/nine-map-bound.json',pins)
        for name,digest in self.shared['sources'].items():
            self.assertEqual(pins[name],digest)
        for name,digest in pins.items():
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertCountEqual([(r['shape'],r['mask']) for r in data['rows']],
                              product((*SHAPES,'common'),MASKS))
        self.assertEqual(tuple(data['dims']),DIMS)
        self.assertEqual(data['stepMm'],self.shared['refinedStepMm'])
        self.assertEqual(data['nominalL'],read('nine-reserve')['reserveL'])
        self.assertAlmostEqual(data['stepMm']**3*12**3/1e6,data['nominalL'],places=10)
        for k in ('installedVolume','adjustmentVerified','physicalFit'):
            self.assertIsNone(data[k])

    def test_common_identity(self):
        for kind in MASKS:
            union = 0
            for shape in SHAPES:
                union |= int(self.rows[shape,kind]['blockedHex'],16)
            shared = self.rows['common',kind]
            self.assertEqual(format(union,'x'),shared['blockedHex'])
            prior, = [r for r in self.shared['rows'] if r['cohort']=='combined'
                      and r['mask']==kind and tuple(r['dims'])==DIMS]
            for k in ('blockedHex','maxCells','maxLitres','cubePossible','widePossible'):
                self.assertEqual(shared[k],prior[k])
            for metric in ('wholeCells','maxCells'):
                self.assertLessEqual(shared[metric],min(self.rows[s,kind][metric] for s in SHAPES))

    def test_guarding_cannot_create_space(self):
        for shape in (*SHAPES,'common'):
            relaxed,guarded = (self.rows[shape,key] for key in MASKS)
            body = int(relaxed['blockedHex'],16)
            self.assertEqual(body & int(guarded['blockedHex'],16),body)
            for key in ('wholeCells','maxCells','cubePossible','widePossible'):
                self.assertLessEqual(guarded[key],relaxed[key])

    def test_independent_maxima(self):
        unit = self.data['nominalL']/12**3
        for case,row in self.rows.items():
            with self.subTest(case=case):
                mask = int(row['blockedHex'],16)
                self.assertTrue(0<mask<1<<prod(DIMS))
                whole,upper,cube,wide = check_rectangles(mask)
                self.assertEqual(row['wholeCells'],whole)
                self.assertEqual(row['maxCells'],upper)
                self.assertIs(row['cubePossible'],cube)
                self.assertIs(row['widePossible'],wide)
                self.assertAlmostEqual(row['wholeL'],whole*unit,places=10)
                self.assertAlmostEqual(row['maxLitres'],upper*unit,places=10)

    def test_nominal_exclusion_vs_unresolved(self):
        nominal = self.data['nominalL']
        # A bound below nominal even on the relaxed body-only mask
        # excludes this case without relying on the shared placement.
        self.assertLess(self.rows['short','openTube']['maxLitres'],nominal)
        for shape in ('middle','tall'):
            relaxed = self.rows[shape,'openTube']
            self.assertLess(relaxed['wholeL'],nominal)
            self.assertGreater(relaxed['maxLitres'],nominal)
            self.assertLess(self.rows[shape,'guarded']['maxLitres'],nominal)
        # Two prescribed aspect ratios are excluded even when the bound
        # leaves other translated cuboids unresolved.
        for row in self.rows.values():
            self.assertIs(row['cubePossible'],False)
            self.assertIs(row['widePossible'],False)


if __name__=='__main__':
    unittest.main()
