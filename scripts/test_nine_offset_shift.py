"""Offline checks for the 1.90 litre pair and the archived lower-body moments."""
from itertools import product
from math import dist, prod
import unittest

from scripts import nine_offset_shift as study


class Synthetic(unittest.TestCase):
    def test_same_centre_has_only_uniform_spread(self):
        baseline = dict(lowerKg=75.,totalKg=150.,lowerMm=[-275.,-16.],lowerPitchKgM2=6.,
                        activeKg=[.4,.5],storedKg=[.32,.42],stepMs=.5,gearKg=30.)
        snap = study.snapshot(baseline,[-294.,-18.],[0.,-294.,-18.],[200.,30.,60.],9.81,
                              'minimum',.32)
        self.assertEqual(snap['shiftMm'],[0.,0.])
        self.assertEqual(snap['pointDeltaKgM2'],0)
        self.assertAlmostEqual(snap['pitchDeltaKgM2'],.32*(.06**2+.12**2)/12,places=12)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.prior = study.read('project/nine-lower-shift.json')
        cls.stock = {r['stepMs']:r for r in cls.prior['rows'] if r['carriedM']==10}

    def test_mirrored_boxes_in_guarded_field(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        for field in ('physicalFit','loadedMotion'):
            self.assertIsNone(d[field])
        self.assertEqual(d['preMm'],self.prior['preMm'])
        layout = study.read('project/nine-lower-offset.json')
        self.assertEqual(d['boxes'],layout['representative'])
        guarded, = [r for r in layout['rows'] if r['mask']=='guarded']
        left,right = sorted(d['boxes'],key=lambda b:b['centerMm'][0])
        x,y,z = left['centerMm']
        self.assertLess(x,0)
        self.assertEqual(left['halfMm'],right['halfMm'])
        for a,b in zip(right['centerMm'],(-x,y,z),strict=True):
            self.assertAlmostEqual(a,b,places=9)
        for a,b in zip(d['centreMm'],(0,y,z),strict=True):
            self.assertAlmostEqual(a,b,places=9)
        field = study.read('project/nine-lower-map.json')
        mask, = [r for r in field['rows'] if (r['shape'],r['mask'])==('common','guarded')]
        blocked = int(mask['blockedHex'],16)
        nx,ny,_ = field['dims']
        step = field['stepMm']
        for box,raw in zip(d['boxes'],guarded['boxes'],strict=True):
            self.assertGreater(min(box['halfMm']),0)
            self.assertAlmostEqual(8*prod(box['halfMm'])/1e6,.95,places=9)
            ranges = []
            for j,(c,h) in enumerate(zip(box['centerMm'],box['halfMm'],strict=True)):
                origin = field['originMm'][j]+step*field['offsets'][j]
                n = field['dims'][j]
                low = origin+raw['lo'][j]*step
                high = origin+raw['hi'][j]*step
                self.assertAlmostEqual(c,(low+high)/2,places=9)
                self.assertAlmostEqual((2*h/(high-low))**3,1.90/guarded['litres'],places=9)
                self.assertGreaterEqual(c-h,origin-1e-8)
                self.assertLessEqual(c+h,origin+n*step+1e-8)
                cells = [k for k in range(n) if abs(origin+step*(k+.5)-c)<h+step/2-1e-8]
                self.assertTrue(cells)
                ranges.append(cells)
            for i,j,k in product(*ranges):
                self.assertFalse((blocked >> (i+nx*(j+ny*k))) & 1)

    def test_archived_stored_extrema_and_observation(self):
        rows = self.data['rows']
        self.assertCountEqual([(r['stepMs'],r['sample']) for r in rows],
                              product((.25,.5),('minimum','maximum','at22')))
        for r in rows:
            ref = self.stock[r['stepMs']]
            self.assertEqual(ref['boundedThroughS'],24)
            self.assertIsNone(ref['stop'])
            for field in ('totalKg','lowerKg','gearKg'):
                self.assertAlmostEqual(r[field],ref[field],places=10)
            if r['sample']=='at22':
                active,stored = ref['at22']['activeKg'],ref['at22']['storedKg']
            else:
                i = int(r['sample']=='maximum')
                active,stored = ref['activeKg'][1-i],ref['storedKg'][i]
            self.assertAlmostEqual(r['activeKg'],active,places=10)
            self.assertAlmostEqual(r['storedKg'],stored,places=10)
            self.assertAlmostEqual(r['activeKg']+r['storedKg'],10*self.prior['kgPerM'])

    def test_pitch_about_fixed_hinge_and_moving_centre(self):
        old = self.prior['preMm']
        new = self.data['centreMm'][1:]
        for r in self.data['rows']:
            ref = self.stock[r['stepMs']]
            mass = ref['lowerKg']
            moved = r['storedKg']
            before = ref['lowerMm']
            moments = (r['heightKgM'],r['depthKgM'])
            after = []
            for i in range(2):
                delta = moved*(new[i]-old[i])
                self.assertAlmostEqual(moments[i],delta/1000,places=10)
                self.assertAlmostEqual(r['shiftMm'][i],delta/mass,places=9)
                self.assertAlmostEqual(r['wholeShiftMm'][i],delta/ref['totalKg'],places=9)
                after.append(before[i]+delta/mass)
            self.assertAlmostEqual(r['uprightGravityNm'],self.prior['gravity']*moments[1])

            # Keep the hinge fixed when replacing the stored point, then
            # move the reference axis to the new combined centre.
            def radius2(v):
                return sum(x*x for x in v)/1e6

            initial = ref['lowerPitchKgM2']
            hinge = initial+mass*radius2(before)+moved*(radius2(new)-radius2(old))
            point = hinge-mass*radius2(after)-initial
            self.assertAlmostEqual(r['pointDeltaKgM2'],point,places=10)

            # An independent two-body check treats the remainder as one
            # unchanged segment. The lateral offset drops out of pitch.
            rest = [(mass*c-moved*p)/(mass-moved) for c,p in zip(before,old)]
            reduced = moved*(mass-moved)/mass
            self.assertAlmostEqual(point,reduced*(dist(rest,new)**2-dist(rest,old)**2)/1e6,
                                   places=10)
            spread = sum(moved/2*radius2(b['halfMm'][1:])/3 for b in self.data['boxes'])
            self.assertAlmostEqual(r['spreadKgM2'],spread,places=10)
            self.assertAlmostEqual(r['pitchDeltaKgM2'],point+spread,places=10)
            self.assertAlmostEqual(r['finalPitchKgM2'],initial+point+spread,places=10)


if __name__=='__main__':
    unittest.main()
