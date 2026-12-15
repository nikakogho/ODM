"""Independent offline checks of moving stored mass and adding enclosure mass."""
from itertools import product
from math import prod
import unittest

from scripts import nine_enclosure_mass as study


def squared_mm(v):
    return sum(t*t for t in v)/1e6


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.layout = study.read('project/nine-band-pair.json')
        cls.base = study.read('project/nine-lower-shift.json')
        cls.control = {r['stepMs']/1000:r for r in cls.base['rows'] if r['carriedM']==10}
        cls.shift = {r['stepMs']/1000:r for r in study.read('project/nine-offset-shift.json')['rows']
                     if r['sample']=='at22'}
        cls.static = study.read('project/nine-stock-motion.json')['static']
        cls.model, = [r['model'] for r in study.read('project/posture-path.json')['cases']
                      if (r['kg'],r['profile'])==(120,'tall')]

    def test_layout_and_grid(self):
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('physicalFit','loadedMotion','installedKg'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([(r['dt'],r['addedKg']) for r in self.rows],
                              product((.00025,.0005),(0,.93,1.47)))
        boxes = self.data['boxes']
        actual = self.layout['pair']['boxes']
        self.assertEqual(len(boxes),2)
        for box,source in zip(boxes,actual,strict=True):
            for key in ('centerMm','halfMm'):
                self.assertEqual(box[key],source[key])
        self.assertAlmostEqual(sum(8*prod(b['halfMm'])/1e6 for b in boxes),
                               self.layout['pair']['litres'])
        self.assertLess(self.layout['pair']['litres'],self.layout['lowestSampledL'])
        self.assertIsNone(self.layout['fullReplay'])
        a,b = boxes
        self.assertAlmostEqual(a['centerMm'][0],-b['centerMm'][0])
        self.assertEqual(a['centerMm'][1:],b['centerMm'][1:])
        self.assertEqual(a['halfMm'],b['halfMm'])

    def test_price_examples_and_missing_mass(self):
        budget = study.read('project/nine-split-budget.json')
        known = {r['name']:r for r in budget['rows'] if r['carriedM']==10}
        self.assertCountEqual(self.data['prices'],list(known.values()))
        for price in self.data['prices']:
            ref = known[price['name']]
            self.assertEqual(price['pairKg'],ref['pairKg'])
            if ref['pairKg'] is None:
                self.assertIsNone(price['additiveKg'])
            else:
                self.assertAlmostEqual(price['additiveKg'],ref['additiveKg'])
                for row in self.rows:
                    if row['addedKg']==price['pairKg']:
                        self.assertAlmostEqual(row['gearKg'],price['additiveKg'])
        self.assertCountEqual([r['pairKg'] for r in self.data['prices']],[.93,1.47,None])

    def test_prior_recordings_and_failed_controls(self):
        controls = self.data['controls']
        prior = {r['rawHash']:r for r in self.base['rows']}
        self.assertCountEqual([r['rawHash'] for r in controls],prior.keys())
        for r in controls:
            source = prior[r['rawHash']]
            self.assertEqual((r['dt']*1000,r['carriedM']),(source['stepMs'],source['carriedM']))
            self.assertEqual((r['motionStop'],r['endS']),(source['stop'],source['endS']))
            self.assertAlmostEqual(r['pitchKgM2'],source['lowerPitchKgM2'])
            self.assertAlmostEqual(r['depthKgM'],source['lowerKg']*source['lowerMm'][1]/1000)
            self.assertEqual(r['lowerMm'],source['lowerMm'])
            for key in ('gearKg','lowerKg'):
                self.assertAlmostEqual(r[key],source[key])

    def test_fixed_hinge_transfer_and_centroidal_pitch(self):
        old = self.base['preMm']
        boxes = self.data['boxes']
        for r in self.rows:
            dt,added = r['dt'],r['addedKg']
            baseline = self.control[dt]
            stored = baseline['at22']['storedKg']
            self.assertAlmostEqual(r['storedKg'],stored,places=11)
            self.assertAlmostEqual(r['storedKg'],self.shift[dt]['storedKg'],places=11)
            for key in ('lowerKg','gearKg','totalKg'):
                self.assertAlmostEqual(r[key],baseline[key]+added,places=10)
            self.assertAlmostEqual(r['totalKg'],120+r['gearKg'])
            self.assertAlmostEqual(r['totalKg']-r['lowerKg'],self.static['upperKg'])

            # Remove just the original stored point. The active mass remains
            # on the model. Distribute the contents and enclosure once.
            mass = baseline['lowerKg']
            c = baseline['lowerMm']
            hinge = baseline['lowerPitchKgM2']+mass*squared_mm(c)-stored*squared_mm(old)
            change = [-stored*v for v in old]
            spread = 0.
            for box in boxes:
                part = (stored+added)/2
                _,y,z = box['centerMm']
                _,hy,hz = box['halfMm']
                change[0] += part*y
                change[1] += part*z
                hinge += part*(squared_mm([y,z])+squared_mm([2*hy,2*hz])/12)
                spread += part*squared_mm([2*hy,2*hz])/12
            after = [(mass*v+w)/(mass+added) for v,w in zip(c,change,strict=True)]
            for j,key in enumerate(('heightKgM','depthKgM')):
                self.assertAlmostEqual(r[key],change[j]/1000,places=10)
                self.assertAlmostEqual(r['lowerMm'][j],after[j],places=9)
            self.assertAlmostEqual(r['pitchKgM2'],hinge-(mass+added)*squared_mm(after),places=10)
            self.assertAlmostEqual(r['spreadKgM2'],spread,places=10)

    def test_heel_with_fixed_upper_and_changed_total(self):
        heel = self.model['sole'][0][1]*1000
        initial = self.static['heelMm']+heel
        for r in self.rows:
            ref = r['static']
            for key in ('kg','case','planeMm','stepMm','order','upper','upperKg','upperInertia'):
                self.assertEqual(ref[key],self.static[key])
            for key in ('gearKg','lowerKg','heelMm'):
                self.assertAlmostEqual(r[key],ref[key],places=9)
            baseline = self.control[r['dt']]
            # Use the unchanged upper moment implied by the old sole margin.
            support_mm = (initial*baseline['totalKg']+1000*r['depthKgM'])/r['totalKg']
            self.assertAlmostEqual(r['heelMm'],support_mm-heel,places=8)
            self.assertAlmostEqual(ref['start']['loadN']-self.static['start']['loadN'],
                                   r['addedKg']*self.model['gravity'],places=7)


if __name__=='__main__':
    unittest.main()
