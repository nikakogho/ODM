"""Offline mask, component and collision controls for the recorded lower field."""
from hashlib import sha256
from itertools import product
from math import floor, prod
import unittest

from scripts.nine_free_shape import ROOT, read
from scripts.test_nine_free_shape import independent, components


def hand_cells():
    """Map two archived points inside the hand surfaces back to grid indices."""
    chosen = read('project/nine-band-adjust.json')
    box = chosen['results']['height']
    starts = dict(zip(chosen['shapes'],box['starts'],strict=True))
    scene = read('project/nine-adjust-hit.json')['conflict']
    if (scene['profile'],scene['clip'],scene['frame'])!=('tall','01_04',3817):
        raise ValueError('Changed hand scene')
    meshes = {r['name']:r for r in scene['meshes']}
    hand = meshes['L hand']
    outer = meshes['Left adjusted']['positions']
    # A convex combination on triangle 81. The three-decimal drawing
    # coordinates have rounding error far smaller than this point's inset.
    ids = hand['indices'][3*81:3*82]
    tall = []
    for i,n in enumerate(box['size']):
        low,high = min(outer[i::3]),max(outer[i::3])
        p = sum(w*hand['positions'][3*j+i] for w,j in zip((.25,.34,.41),ids,strict=True))
        if min(p-low,high-p)<.09:
            raise ValueError('Lost interior tall witness')
        tall.append(starts['tall'][i]+floor(n*(p-low)/(high-low)))
    yield 'tall',tuple(tall)

    # Independent middle witnesses are from frame 3818, one frame after
    # the observed 3817 crossing. Their centres were retained during inset.
    cut = read('project/nine-band-inset.json')
    if (cut['boundShape'],cut['boundFrame'])!=('middle',3818):
        raise ValueError('Changed inset comparison')
    for tri in cut['handTriangles']:
        point = [sum(w*x for w,x in zip(tri['weights'],axis,strict=True))
                 for axis in zip(*tri['vertices'],strict=True)]
        yield 'middle',tuple(a+floor(n/2+p/chosen['stepMm']) for a,n,p in
                             zip(starts['middle'],box['size'],point,strict=True))


class Witnesses(unittest.TestCase):
    def test_witnesses_inside_old_clear_cells(self):
        old = read('project/nine-band-pair.json')
        self.assertEqual(list(hand_cells()),[('tall',(0,16,5)),('middle',(0,19,5)),('middle',(0,19,5))])
        for shape,(x,y,z) in hand_cells():
            self.assertFalse(int(old['individual'][shape],16) & (1<<(x+48*(y+24*z))))


class RecordedField(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read('project/nine-free-frames.json')
        cls.old = read('project/nine-band-pair.json')
        cls.stop = read('project/nine-band-replay.json')

    def test_coverage_and_limits(self):
        d = self.data
        self.assertTrue(d['sources'])
        for path,digest in d['sources'].items():
            self.assertEqual(sha256((ROOT/path).read_bytes()).hexdigest(),digest,path)
        self.assertEqual(d['dims'],[48,24,24])
        self.assertEqual(d['dims'],self.old['dims'])
        self.assertEqual(d['stepMm'],self.old['stepMm'])
        counts = read('project/rig-poses.json')['counts']
        self.assertEqual(sum(r['kept'] for r in counts.values()),7910)
        self.assertEqual(sum(r['omitted'] for r in counts.values()),734)
        self.assertEqual(d['gridPoses'],7910+2)
        self.assertEqual(d['extraFrames'],7171)
        self.assertEqual(d['gridPoses']-self.old['gridPoses'],self.stop['omittedFrames'])
        self.assertEqual(self.stop['omittedFrames']-self.stop['testedFrames'],405)
        self.assertEqual(len({r['key'] for r in d['additions'].values()}),3)
        for digest in (d['omittedHash'],d['worker'],*(r['key'] for r in d['additions'].values())):
            self.assertRegex(digest,r'^[0-9a-f]{64}$')
        self.assertTrue(d['scope'])
        for k in ('loadedMotion','actualPacking','physicalFit'):
            self.assertIsNone(d[k])

    def test_complete_mask_union(self):
        d = self.data
        self.assertCountEqual(d['additions'],['short','middle','tall'])
        for row in [self.old,*d['additions'].values(),d]:
            guarded,surface = (int(row[k],16) for k in ('blockedHex','surfaceHex'))
            self.assertGreater(surface,0)
            self.assertGreater(guarded,0)
            self.assertLessEqual(guarded.bit_length(),prod(d['dims']))
            self.assertEqual(surface & ~guarded,0)
        for key in ('surfaceHex','blockedHex'):
            mask = int(self.old[key],16)
            for row in d['additions'].values():
                mask |= int(row[key],16)
            self.assertEqual(int(d[key],16),mask)

    def test_positive_controls(self):
        # Accumulated masks establish exclusions at these cells. They cannot
        # identify the particular frame or object responsible for each bit.
        adjusted = read('project/nine-band-adjust.json')
        self.assertEqual(self.stop['chosen'],adjusted['chosen'])
        trial = adjusted['results']['height']
        for shape in ('middle','tall'):
            row, = [r for r in self.stop['rows'] if r['shape']==shape]
            e, = row['events']
            self.assertEqual((e['clip'],e['frame'],e['common']),('01_04',3817,['L / L hand']))
            start = trial['starts'][adjusted['shapes'].index(shape)]
            cells = product(*(range(a,a+n) for a,n in zip(start,trial['size'],strict=True)))
            box = sum(1<<(x+48*(y+24*z)) for x,y,z in cells)
            self.assertFalse(box & int(self.old['individual'][shape],16))
            self.assertTrue(box & int(self.data['additions'][shape]['surfaceHex'],16))
        for shape,(x,y,z) in hand_cells():
            self.assertTrue(int(self.data['additions'][shape]['surfaceHex'],16) & (1<<(x+48*(y+24*z))))

    def test_face_connectivity_and_upper_limits(self):
        d = self.data
        initial = {r['mask']:r for r in read('project/nine-free-shape.json')['rows']
                   if r['shape']=='common'}
        self.assertCountEqual(d['rows'],initial)
        for label,key in [('guarded','blockedHex'),('surface','surfaceHex')]:
            for side,cells in independent(d['dims'],int(d[key],16)).items():
                counts = list(components(cells))
                largest = max(counts,default=0)
                row = d['rows'][label][side]
                self.assertEqual(row['free'],len(cells))
                self.assertEqual(row['components'],len(counts))
                self.assertEqual(row['largest'],largest)
                self.assertAlmostEqual(row['freeL'],len(cells)*d['stepMm']**3/1e6)
                self.assertAlmostEqual(row['largestL'],largest*d['stepMm']**3/1e6)
                for k in ('free','largest'):
                    self.assertLessEqual(row[k],initial[label][side][k])
                    self.assertLessEqual(d['rows']['guarded'][side][k],d['rows']['surface'][side][k])

    def test_volume_margins_keep_equal_inventory(self):
        earlier = read('project/nine-free-shape.json')['comparisons']
        current = self.data['comparisons']
        self.assertEqual(len(current),18)
        for row,source in zip(current,earlier,strict=True):
            for k in ('basis','carriedM','perSideL','cellsPerSide'):
                self.assertEqual(row[k],source[k])
            for name,grid in self.data['rows'].items():
                room = row['roomCells'][name]
                needed = source['cellsPerSide']
                self.assertEqual(room['mirrored']+needed,grid['mirrored']['largest'])
                self.assertEqual(room['separate']+needed,min(grid['left']['largest'],grid['right']['largest']))


if __name__=='__main__':
    unittest.main()
