"""Check the seven-frame mask update without loading the original recordings."""
from hashlib import sha256
from itertools import product
from math import floor, prod
import unittest

from scripts import nine_band_pair as study
from scripts.test_nine_lower_offset import largest_pair


class BandPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.base = study.read('project/nine-lower-map.json')
        common, = [r for r in cls.base['rows'] if r['shape']=='common' and r['mask']=='guarded']
        cls.old = int(common['blockedHex'],16)
        cls.blocked = int(cls.data['blockedHex'],16)

    def test_updated_mask(self):
        r = self.data
        self.assertEqual(r['sources'],study.sources())
        for field in ('dims','originMm','offsets','stepMm'):
            self.assertEqual(r[field],self.base[field])
        self.assertEqual(sha256(r['blockedHex'].encode()).hexdigest(),
                         '46f32fee2028385beb7c0b5c24313fc9af7c7e36e92815d7f2d5b8359b7ca549')
        self.assertLessEqual(self.blocked.bit_length(),prod(r['dims']))
        self.assertFalse(self.old & ~self.blocked)
        self.assertEqual((self.blocked^self.old).bit_count(),r['newCells'])
        self.assertEqual(r['newCells'],260)
        self.assertEqual(r['gridPoses'],self.base['poses']+7)
        self.assertCountEqual([(a['shape'],a['mesh']) for a in r['details']],
                              product(('short','middle','tall'),(28,56)))
        self.assertEqual(max(a['newCells'] for a in r['details']),r['newCells'])
        masks = [int(r['individual'][s],16) for s in ('short','middle','tall')]
        self.assertEqual(self.blocked,masks[0]|masks[1]|masks[2])
        surface = int(r['surfaceHex'],16)
        self.assertFalse(surface & ~self.blocked)
        self.assertEqual((self.blocked & ~self.old & ~surface).bit_count(),r['newGuardOnly'])
        self.assertEqual(r['newByPart'],dict(body=0,gear=0,harness=7))
        self.assertEqual((surface & ~self.old).bit_count(),7)

    def test_contact_cells(self):
        prior = study.read('project/nine-offset-guard.json')
        cut = study.read('project/nine-offset-cut.json')
        self.assertEqual(self.data['extraClip'],cut['clip'])
        hits = set()
        nx,ny,_ = self.base['dims']
        for mesh in cut['rows']:
            self.assertEqual([v['frame'] for v in mesh['events']],self.data['extraFrames'])
            for event in mesh['events']:
                values = zip(event['pointMm'],prior['pair'][0]['centerMm'],
                             self.base['originMm'],self.base['offsets'],strict=True)
                x,y,z = [floor((p+c-o)/self.base['stepMm']-a) for p,c,o,a in values]
                index = x+nx*(y+ny*z)
                self.assertFalse(self.old>>index & 1)
                self.assertTrue(self.blocked>>index & 1)
                self.assertTrue(int(self.data['surfaceHex'],16)>>index & 1)
                hits.add((x,y,z))
        self.assertEqual(hits,{(8,7,2)})
        # Exclude just this independently witnessed contact, ignoring the other 259.
        cell, = hits
        x,y,z = cell
        one = self.old | (1 << (x+nx*(y+ny*z)))
        count = largest_pair(self.base['dims'],one)
        self.assertEqual(count,768)
        self.assertLess(count*self.base['stepMm']**3/1e6,prior['litres'])

    def test_maximum_pair(self):
        r = self.data
        dims,step = r['dims'],r['stepMm']
        unit = step**3/1e6
        self.assertAlmostEqual(largest_pair(dims,self.old)*unit,r['priorL'])
        pair = r['pair']
        self.assertEqual(pair['cells'],largest_pair(dims,self.blocked))
        self.assertEqual(pair['cells'],504)
        self.assertAlmostEqual(pair['litres'],pair['cells']*unit)
        a,b = pair['boxes']
        nx,ny,_ = dims
        self.assertEqual(a['lo'][0]+b['hi'][0],nx)
        self.assertEqual(a['hi'][0]+b['lo'][0],nx)
        self.assertLessEqual(a['hi'][0],b['lo'][0])
        for key in ('lo','hi'):
            self.assertEqual(a[key][1:],b[key][1:])
        for box in (a,b):
            spans = []
            for k,(lo,hi,n) in enumerate(zip(box['lo'],box['hi'],dims,strict=True)):
                self.assertTrue(0<=lo<hi<=n)
                spans.append(range(lo,hi))
                self.assertAlmostEqual(box['centerMm'][k],r['originMm'][k]+step*(lo+hi-n)/2)
                self.assertAlmostEqual(box['halfMm'][k],step*(hi-lo)/2)
            self.assertEqual(prod(map(len,spans)),box['cells'])
            self.assertEqual(2*box['cells'],pair['cells'])
            self.assertFalse(any(self.blocked>>(x+nx*(y+ny*z)) & 1 for x,y,z in product(*spans)))

    def test_stop_below_catalogue_volumes(self):
        r = self.data
        refs = {v['basis']:v for v in study.read('project/nine-offset-space.json')['rows']}
        capacity = r['pair']['litres']
        self.assertCountEqual([v['basis'] for v in r['comparisons']],refs)
        for v in r['comparisons']:
            for key in ('sampled','covered','lighter'):
                need = refs[v['basis']][key+'Ml']/500
                self.assertAlmostEqual(v[key+'L'],need)
                self.assertAlmostEqual(v[key+'RoomMl'],1000*(capacity-need))
                if v['basis']!='ideal':
                    self.assertLess(capacity,need)
        self.assertEqual(r['lowestSampledL'],min(v['sampledMl']/500 for k,v in refs.items() if k!='ideal'))
        for field in ('fullReplay','actualPacking','physicalFit'):
            self.assertIsNone(r[field])
