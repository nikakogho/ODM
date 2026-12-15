"""Independent lateral first moments at every corner of the archived intervals."""
from hashlib import sha256
from itertools import product
from math import fsum
from pathlib import Path
import unittest

from scripts import nine_bias_bounds as study


class Bounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.layout = study.read('project/nine-boxes.json')['layouts']['flat']['items']
        cls.lateral = study.read('project/nine-lateral.json')
        cls.bias = study.read('project/nine-region-bias.json')
        cls.mass = [v['kg'] for v in cls.lateral['boxes']]
        cls.x = [v['centre'][0] for v in cls.layout]
        cls.half = [v['mm'][0]/2 for v in cls.layout]
        cls.nominal = fsum(m*x for m,x in zip(cls.mass,cls.x,strict=True))
        cls.groups = dict(controller=[2],other=[3],electronics=[2,3],power=[4],
                          limiter=[0],drive=[5],brake=[7],pairedLimiters=[0,1],
                          pairedDrives=[5,6],pairedBrakes=[7,8],all=list(range(9)))

    def test_archived_inputs_and_nominal_moment(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d,study.report())
        root = Path(__file__).resolve().parents[1]
        for name in ('scripts/nine_bias_bounds.py','project/nine-boxes.json',
                     'project/nine-lateral.json','project/nine-region-bias.json'):
            self.assertEqual(d['sources'][name],sha256((root/name).read_bytes()).hexdigest())
        for i,(box,source,weight) in enumerate(zip(d['boxes'],self.layout,
                                                   self.lateral['boxes'],strict=True)):
            self.assertEqual((box['key'],i),(source['key'],source['index']))
            self.assertEqual(box['key'],weight['key'])
            self.assertEqual(box['kg'],weight['kg'])
            self.assertEqual(box['xMm'],weight['xMm'])
            self.assertEqual(box['xMm'],self.x[i])
            self.assertEqual(box['halfMm'],self.half[i])
        self.assertAlmostEqual(self.nominal,65.8)
        self.assertAlmostEqual(d['nominalKgMm'],self.nominal)
        self.assertAlmostEqual(self.lateral['lateralKgMm'],self.nominal)
        self.assertAlmostEqual(self.bias['lateralKgMm'],self.nominal)
        for k in ('measuredOffset','installedMass','dynamicBalance'):
            self.assertIsNone(d[k])
        self.assertEqual(d['controls']['sagittalKgMm'],0)
        self.assertAlmostEqual(d['controls']['reflectedKgMm'],-self.nominal)
        self.assertAlmostEqual(d['equalizingTransferKg'],(self.mass[3]-self.mass[2])/2)

    def check_groups(self,observed,peak):
        self.assertCountEqual(observed.keys(),self.groups.keys())
        for name,indices in self.groups.items():
            row = observed[name]
            self.assertCountEqual(row['indices'],indices)
            # Rebuild the nine absolute positions, independent of the
            # group's nominal moment. Include both signs of stored bias.
            positions = [(x-h,x+h) if i in indices else (x,)
                         for i,(x,h) in enumerate(zip(self.x,self.half,strict=True))]
            corners = [fsum(m*x for m,x in zip(self.mass,p,strict=True))
                       for p in product(*positions)]
            points = [v+shift for v,shift in product(corners,(-peak,peak))]
            self.assertAlmostEqual(row['maxKgMm'],max(corners)-self.nominal,places=9)
            lo,hi = row['intervalKgMm']
            self.assertAlmostEqual(lo,min(points),places=9)
            self.assertAlmostEqual(hi,max(points),places=9)
            self.assertIs(row['canReverse'],min(points)<0<max(points))
            # The uncapped displacement moves every selected centre by
            # the same signed amount, even if a single box lacks the room.
            x0 = [x-row['zeroMm'] if i in indices else x for i,x in enumerate(self.x)]
            self.assertAlmostEqual(fsum(m*x for m,x in zip(self.mass,x0,strict=True)),peak,
                                   places=9)
            limit = row['withinBoxZeroMm']
            if min(points)>0:
                self.assertIsNone(limit)
            else:
                self.assertGreaterEqual(limit,0)
                self.assertLessEqual(limit,max(self.half[i] for i in indices))
                movement = fsum(self.mass[i]*min(limit,self.half[i]) for i in indices)
                self.assertAlmostEqual(self.nominal-peak-movement,0.,places=9)

    def test_touching_zero_is_not_reversal(self):
        parts = [dict(kg=1.,halfMm=2.),dict(kg=2.,halfMm=6.)]
        for sign in (-1,1):
            # The first box saturates after 2 mm. The second must travel 4 mm.
            limited = study.bounds(parts,[0,1],sign*11.,1.)
            self.assertEqual(limited['withinBoxZeroMm'],4.)
            touch = study.bounds(parts,[0,1],sign*15.,1.)
            self.assertEqual(touch['withinBoxZeroMm'],6.)
            self.assertFalse(touch['canReverse'])
            self.assertIn(0.,touch['intervalKgMm'])

    def test_box_limits_before_storage_correction(self):
        groups = self.data['groups']
        self.check_groups(groups,0.)
        for name in ('controller','other'):
            self.assertFalse(groups[name]['canReverse'])
            self.assertGreater(groups[name]['zeroMm'],self.half[groups[name]['indices'][0]])
        self.assertTrue(groups['electronics']['canReverse'])
        self.assertAlmostEqual(groups['electronics']['zeroMm'],32.9)

    def test_equal_inventory_limit_and_unassigned_upper_mass(self):
        rows = self.data['rows']
        self.assertCountEqual([(r['kg'],r['dt']) for r in rows],product((60,120),(.00025,.0005)))
        left,right = self.bias['limitsMm']
        for r in rows:
            source, = [v for v in self.bias['rows'] if (v['kg'],v['dt'])==(r['kg'],r['dt'])]
            peak = (right-left)*source['peakPairKg']/2
            self.assertAlmostEqual(r['peakKgMm'],peak,places=9)
            self.assertAlmostEqual(r['remainingKgMm'],source['remainingKgMm'],places=9)
            self.assertAlmostEqual(r['remainingKgMm']+peak,self.nominal,places=9)
            self.assertGreater(r['remainingKgMm'],0)
            self.check_groups(r['withPeak'],peak)
            shape = 'short' if r['kg']==60 else 'tall'
            mass, = [v for v in self.lateral['rows'] if (v['shape'],v['kg'])==(shape,r['kg'])]
            upper = mass['upperGearKg']-fsum(self.mass)
            self.assertAlmostEqual(r['upperKg'],mass['unassignedUpperKg'],places=10)
            self.assertAlmostEqual(upper*r['upperZeroMm'],self.nominal,places=9)
            self.assertAlmostEqual(upper*r['upperWithPeakZeroMm']+peak,self.nominal,places=9)
            self.assertAlmostEqual(upper*self.data['halfSpanMm'],r['upperAtHalfSpanKgMm'])
            lower = r['otherAllowances']
            self.assertAlmostEqual(lower['frame']['kg'],mass['frameKg'])
            self.assertAlmostEqual(lower['rollers']['kg'],self.lateral['inventory']['rollersKg'])
            self.assertAlmostEqual(lower['harness']['kg'],
                                   self.lateral['inventory']['harnessAllowanceKg'])
            self.assertAlmostEqual(lower['emptyPair']['kg'],.93)
            self.assertAlmostEqual(fsum(v['kg'] for v in lower.values())+.82+mass['upperGearKg'],
                                   r['gearKg'])
            for allowance in lower.values():
                self.assertAlmostEqual(allowance['kg']*allowance['zeroMm'],self.nominal)
                self.assertAlmostEqual(allowance['kg']*allowance['withPeakZeroMm']+peak,self.nominal)


if __name__=='__main__':
    unittest.main()
