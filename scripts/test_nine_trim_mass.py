"""Independent mass and moment checks on the smaller mirrored region."""
from hashlib import sha256
from itertools import product
from math import fsum
from pathlib import Path
import unittest

from scripts import nine_trim_mass as study


def integrals(field):
    """Integrate y, z and squared distance to the pitch axis over whole cubes."""
    h = field['stepMm']/1000
    means,seconds = [],[]
    for j in (1,2):
        start = field['originMm'][j]/1000+h*field['offsets'][j]
        faces = [start+h*cell[j] for cell in field['cells']]
        means.append(fsum(((a+h)**2-a**2)/(2*h) for a in faces)/len(faces))
        seconds.append(fsum(((a+h)**3-a**3)/(3*h) for a in faces)/len(faces))
    return means,sum(seconds)


def square(point):
    return sum(x*x for x in point)


def difference(old,first,second,stored):
    """Remove the old distributed stock and add the new one at a fixed hinge."""
    before,rb = first
    after,ra = second
    original = old['storedKg']
    hardware = old['addedKg']
    point = [x/1000 for x in old['preMm']]
    # Active mass stays at the original point. Total segment mass is fixed.
    delta = [(stored+hardware)*y-(original+hardware)*x+(original-stored)*p
             for x,y,p in zip(before,after,point,strict=True)]
    hinge = (stored+hardware)*ra-(original+hardware)*rb+(original-stored)*square(point)
    mass = old['lowerKg']
    centre = [x/1000 for x in old['lowerMm']]
    new = [v+w/mass for v,w in zip(centre,delta,strict=True)]
    pitch = hinge + mass*(square(centre)-square(new))
    return dict(heightKgM=delta[0],depthKgM=delta[1],pitchKgM2=pitch,
                heelMm=1000*delta[1]/old['totalKg'])


class Synthetic(unittest.TestCase):
    def test_zero_forward_and_reverse_transfer(self):
        row = dict(lowerMm=[-200.,0.],preMm=[-200.,0.],lowerKg=40.,totalKg=80.)
        region = dict(centreMm=[-200.,100.],spreadM2=.002)
        for q in (-.2,0.,.2):
            delta = study.variable(row,region,q)
            self.assertEqual(delta['heightKgM'],0.)
            self.assertAlmostEqual(delta['depthKgM'],.1*q)
            self.assertAlmostEqual(delta['heelMm'],100*q/80)
            # Moving mass away from the original centre adds both the
            # radial term and the spread, before the axis is recentered.
            self.assertAlmostEqual(delta['pitchKgM2'],.012*q-40*(.1*q/40)**2,places=12)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.before = study.read('project/nine-region.json')
        cls.after = study.read('project/nine-region-trim.json')
        cls.original = integrals(cls.before)
        cls.adjusted = integrals(cls.after)
        controls = study.read('project/nine-region-mass.json')
        cls.old = {(v['kg'],v['dt']):v for v in controls['rows'] if v['addedKg']==.93}
        motion = study.read('project/nine-region-motion.json')
        cls.motion = {(v['kg'],v['dt']):v for v in motion['rows']}

    def test_pins_and_uniform_region(self):
        pins = self.data['sources']
        self.assertEqual(pins,study.sources())
        for field in ('loadedMotion','actualPacking','measuredOffset','physicalFit'):
            self.assertIsNone(self.data[field])
        root = Path(__file__).resolve().parents[1]
        for name in ('scripts/nine_trim_mass.py','project/nine-region-trim.json',
                     'project/nine-region-mass.json','project/nine-region-motion.json'):
            self.assertEqual(pins[name],sha256((root/name).read_bytes()).hexdigest())
        for name in ('dims','stepMm','originMm','offsets'):
            self.assertEqual(self.before[name],self.after[name])
        full = set(map(tuple,self.before['cells']))
        keep = set(map(tuple,self.after['cells']))
        self.assertTrue(keep<full)
        self.assertEqual((len(full),len(keep)),(881,725))
        self.assertEqual(len(keep),len(self.after['cells']))
        region = self.data['region']
        self.assertEqual(region['cellsPerSide'],len(keep))
        self.assertAlmostEqual(region['perSideL'],len(keep)*self.after['stepMm']**3/1e6)
        centre,second = self.adjusted
        for actual,m in zip(region['centreMm'],centre,strict=True):
            self.assertAlmostEqual(actual,1000*m,places=9)
        self.assertAlmostEqual(region['spreadM2'],second-square(centre),places=11)

    def test_same_lateral_extent_and_equal_share_limit(self):
        def faces(data):
            x = [v[0] for v in data['cells']]
            first = data['originMm'][0]+data['offsets'][0]*data['stepMm']
            return [first+v*data['stepMm'] for v in (min(x),max(x)+1)]

        left,right = faces(self.after)
        self.assertEqual([left,right],faces(self.before))
        self.assertAlmostEqual(self.data['lateralSpanMm'],right-left)
        nominal = study.read('project/nine-lateral.json')['lateralKgMm']
        for r in self.data['rows']:
            peak = r['peakKg']*(right-left)/2
            self.assertAlmostEqual(r['lateralPeakKgMm'],peak,places=9)
            self.assertAlmostEqual(r['lateralRemainingKgMm'],nominal-peak,places=9)

    def test_trim_only_changes_distribution(self):
        rows = self.data['rows']
        self.assertCountEqual([(r['kg'],r['dt']) for r in rows],product((60,120),(.00025,.0005)))
        for r in rows:
            old = self.old[r['kg'],r['dt']]
            for field in ('shape','addedKg','rawHash','paidEachM','preMm'):
                self.assertEqual(r[field],old[field])
            for field in ('storedKg','activeKg','gearKg','lowerKg','totalKg'):
                self.assertAlmostEqual(r[field],old[field],places=10)
            expected = difference(old,self.original,self.adjusted,old['storedKg'])
            for field,value in expected.items():
                self.assertAlmostEqual(r['trim'][field],value,places=9)
                self.assertAlmostEqual(r[field]-old[field],value,places=9)
            for j,key in enumerate(('heightKgM','depthKgM')):
                mm = 1000*expected[key]/old['lowerKg']
                self.assertAlmostEqual(r['lowerMm'][j]-old['lowerMm'][j],mm,places=9)
            self.assertAlmostEqual(r['heelMm'],r['static']['heelMm'],places=9)
            self.assertEqual(r['static']['upper'],old['static']['upper'])

    def test_storage_extrema_from_previous_motion(self):
        for r in self.data['rows']:
            previous = self.motion[r['kg'],r['dt']]
            self.assertEqual(previous['controlHash'],r['rawHash'])
            low,high = previous['trial']['paidRangeM']
            self.assertEqual(previous['capacityThroughS'],24)
            self.assertEqual(previous['availableEachM'],5.)
            self.assertLessEqual(r['minKg'],r['storedKg'])
            self.assertLessEqual(r['storedKg'],r['peakKg'])
            for field,weight,paid in [('minimum','minKg',high),('peak','peakKg',low)]:
                stored = .082*(10-2*paid)
                self.assertAlmostEqual(r[weight],stored,places=11)
                expected = difference(r,self.adjusted,self.adjusted,stored)
                for key,value in expected.items():
                    self.assertAlmostEqual(r[field][key],value,places=9)


if __name__=='__main__':
    unittest.main()
