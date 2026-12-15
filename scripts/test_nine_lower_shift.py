"""Offline checks of a fixed-hinge mass redistribution on the tall model."""
from itertools import product
from math import cos, dist, hypot, pi, sin
import unittest

from scripts import nine_lower_shift as study


def key(case):
    return case['variant'],case['level'],case['litres']


def squared(vector):
    return sum(x*x for x in vector)


class Synthetic(unittest.TestCase):
    def test_interior_inertia_extremum_and_limits(self):
        # 4 - (m-2)^2 peaks at 2, strictly above both endpoints.
        self.assertEqual(study.quadratic(4,1,0,3),[0,4])
        self.assertEqual(study.quadratic(-2,0,1,3),[-6,-2])
        self.assertEqual(study.quadratic(4,1,3,3),[3,3])
        for args in ((4,1,3,2),(4,1,-1,2),(4,-1,0,2)):
            with self.assertRaises(ValueError):
                study.quadratic(*args)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.model, = [r['model'] for r in study.read('project/posture-path.json')['cases']
                      if (r['profile'],r['kg'])==('tall',120)]
        cls.match, = [r for r in study.read('project/nine-lower-match.json')['rows']
                      if (r['shape'],r['kg'])==('tall',120)]
        cls.boxes = {key(c):c for c in cls.match['cases']}
        small = study.read('project/nine-stock-motion.json')
        middle = study.read('project/nine-range-motion.json')
        cls.runs = {(m,1000*r['dt']):r for m,rows in
                    ((10,small['rows']),(32,middle['rows']),(50,small['control'])) for r in rows}
        cls.bounds = {r['stepMs']:r for r in study.read('project/nine-inventory-runs.json')['rows']
                      if (r['shape'],r['kg'])==('tall',120)}

    def assertPair(self,actual,expected):
        self.assertEqual(len(actual),2)
        for a,b in zip(actual,expected,strict=True):
            self.assertAlmostEqual(a,b,places=9)

    def test_coverage_and_unchanged_bodies(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        for k in ('physicalFit','loadedMotion'):
            self.assertIsNone(d[k])
        self.assertEqual(d['gravity'],self.model['gravity'])
        self.assertPair(d['preMm'],self.match['preMm'])
        line = study.read('project/system-inputs.json')['line']
        self.assertEqual(d['kgPerM'],line['gramsPerMetre']/1000)
        self.assertCountEqual([(r['carriedM'],r['stepMs']) for r in d['rows']],
                              product((10,32,50),(.25,.5)))
        a = self.model['flat']
        for r in d['rows']:
            run = self.runs[r['carriedM'],r['stepMs']]
            self.assertEqual(run['rawHash'],r['rawHash'])
            b = run['body']
            self.assertAlmostEqual(r['gearKg'],run['gearKg'])
            self.assertAlmostEqual(r['totalKg'],b['totalKg'])
            self.assertAlmostEqual(r['totalKg'],120+r['gearKg'])
            self.assertAlmostEqual(r['lowerKg'],b['lowerKg'])
            self.assertAlmostEqual(r['lowerPitchKgM2'],b['lowerInertia'][0])
            _,y,z = b['lowerCentre']
            self.assertPair(r['lowerMm'],[1000*(z*sin(a)-y*cos(a)),-1000*(y*sin(a)+z*cos(a))])
            self.assertEqual((r['stop'],r['endS']),(run['summary']['stop'],run['summary']['endS']))

    def test_payout_windows_and_two_sided_mass(self):
        rate = self.data['kgPerM']
        diameter = study.read('project/nine-volume.json')['diameterMm']
        litres_per_m = pi*(diameter/2)**2/1000
        for r in self.data['rows']:
            length,step = r['carriedM'],r['stepMs']
            if length==50:
                bound = self.bounds[step]
                self.assertEqual((r['boundedThroughS'],r['endS']),(12,22))
                self.assertIsNone(r['fullStoredRangeKg'])
                paid = [bound['tickLowerM'],bound['tickUpperM']]
            else:
                self.assertEqual((r['boundedThroughS'],r['endS']),(24,24))
                self.assertPair(r['fullStoredRangeKg'],r['storedKg'])
                paid = self.runs[length,step]['paidRangeM']
            observed = self.runs[length,step]['reading']['paidMm']/1000
            self.assertAlmostEqual(r['at22']['paidM'],observed)
            self.assertAlmostEqual(r['at22']['activeKg'],2*observed*rate)
            self.assertAlmostEqual(r['at22']['storedKg'],(length-2*observed)*rate)
            self.assertPair(r['idealStoredL'],[(length-2*x)*litres_per_m for x in reversed(paid)])
            self.assertPair(r['paidRangeM'],paid)
            self.assertPair(r['activeKg'],[2*x*rate for x in paid])
            self.assertPair(r['storedKg'],[(length-2*x)*rate for x in reversed(paid)])
            for active,stored in zip(r['activeKg'],reversed(r['storedKg'])):
                self.assertAlmostEqual(active+stored,length*rate)
                self.assertGreater(stored,0)

    def test_transfer_about_fixed_hinge(self):
        old = [x/1000 for x in self.match['preMm']]
        self.assertEqual(len(self.boxes),15)
        for r in self.data['rows']:
            self.assertCountEqual(map(key,r['cases']),self.boxes.keys())
            mass = r['lowerKg']
            centre = [x/1000 for x in r['lowerMm']]
            hinge = r['lowerPitchKgM2']+mass*squared(centre)
            lo,hi = r['storedKg']
            for c in r['cases']:
                box = self.boxes[key(c)]
                self.assertEqual(c['hits'],box['hits'])
                self.assertPair(c['deltaMm'],box['deltaMm'])
                new = [x/1000 for x in box['centreMm']]
                values = []
                for moved in (lo,(lo+hi)/2,hi):
                    # First change the hinge moments. Then subtract the
                    # parallel-axis term about the new segment centre.
                    after = [(mass*x-moved*a+moved*b)/mass for x,a,b in zip(centre,old,new)]
                    corrected = hinge+moved*(squared(new)-squared(old))-mass*squared(after)
                    y,z = [mass*(b-a) for a,b in zip(centre,after)]
                    values.append((1000*dist(centre,after),y,z,corrected-r['lowerPitchKgM2']))
                for field,samples in zip(('shiftMm','heightKgM','depthKgM','pitchDeltaKgM2'),
                                         zip(*values),strict=True):
                    self.assertPair(c[field],(min(samples),max(samples)))
                self.assertPair(c['wholeShiftMm'],[x*mass/r['totalKg'] for x in c['shiftMm']])
                self.assertPair(c['uprightGravityNm'],[x*self.data['gravity'] for x in c['depthKgM']])
                self.assertAlmostEqual(c['maxGravityNm'],self.data['gravity']*
                                       max(hypot(y,z) for _,y,z,_ in values),places=9)
                # The lateral distance between the side boxes does not
                # contribute to inertia about the lateral pitch axis.
                height = (box['centreMm'][0]-box['lowestMm'])/1000
                depth = height/2 if c['variant'].endswith('wide') else height
                self.assertAlmostEqual(c['spreadBoundKgM2'],hi*(height**2+depth**2),places=9)


if __name__=='__main__':
    unittest.main()
