"""Offline checks of the adjusted tall pair, including the two label estimates."""
from itertools import product
from math import dist, prod
import unittest

from scripts import nine_adjust_mass as study


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.prior = study.read('project/nine-enclosure-mass.json')
        cls.old = {(r['dt'],r['addedKg']):r for r in cls.prior['rows']}
        cls.catalogue = study.read('project/nine-small-catalogue.json')
        cls.baseline = study.read('project/nine-lower-shift.json')
        cls.body = {r['stepMs']/1000:r for r in cls.baseline['rows'] if r['carriedM']==10}

    def test_inputs_and_controls(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['controls'],self.prior['controls'])
        for field in ('physicalFit','loadedMotion','installedKg','smallPairUsd'):
            self.assertIsNone(self.data[field])
        self.assertEqual(self.data['smallPairKg'],self.catalogue['pairKg'])
        self.assertEqual(self.data['smallPairKg'],.28)
        self.assertCountEqual([(r['dt'],r['addedKg']) for r in self.rows],
                              product((.00025,.0005),(0,.28,.93,1.47)))

    def test_room_is_per_side_under_both_labels(self):
        layout = study.read('project/nine-band-adjust.json')
        self.assertEqual(self.data['boxes'],layout['chosen']['tall'])
        left,right = self.data['boxes']
        self.assertAlmostEqual(left['centerMm'][0],-right['centerMm'][0])
        self.assertEqual(left['centerMm'][1:],right['centerMm'][1:])
        self.assertEqual(left['halfMm'],right['halfMm'])
        ml = prod(2*h for h in left['halfMm'])/1000
        self.assertAlmostEqual(self.data['litres'],2*ml/1000)
        requirements = {r['source']:r['coveredMl'] for r in self.catalogue['rows']}
        for room,label in zip(self.data['smallRoomMl'],('catalogueL','listingL'),strict=True):
            self.assertAlmostEqual(room,ml-requirements[label],places=8)
            self.assertLess(room,0.)

    def test_larger_labels_keep_price_and_mass_assumptions_distinct(self):
        covered = {r['basis']:r['coveredL']
                   for r in study.read('project/nine-band-pair.json')['comparisons']}
        prices = {r['name']:r for r in self.prior['prices']}
        labels = self.data['labels']
        self.assertCountEqual([r['name'] for r in labels],prices.keys())
        self.assertCountEqual([r['addedKg'] for r in labels],[.93,1.47,None])
        for r in labels:
            self.assertEqual(r['addedKg'],prices[r['name']]['pairKg'])
            self.assertEqual(r['coveredL'],covered[r['name']])
            self.assertAlmostEqual(2*r['roomMl']/1000+r['coveredL'],self.data['litres'])
        self.assertEqual([r['addedKg'] for r in labels if r['roomMl']>=0],[1.47])

    def test_lower_mass_recombined_with_fixed_remainder(self):
        old = self.baseline['preMm']
        box = self.data['boxes'][0]
        new = box['centerMm'][1:]
        dims = [2*x/1000 for x in box['halfMm'][1:]]
        for r in self.rows:
            base = self.body[r['dt']]
            stored = base['at22']['storedKg']
            added = r['addedKg']
            self.assertAlmostEqual(r['storedKg'],stored,places=11)
            for key in ('gearKg','lowerKg','totalKg'):
                self.assertAlmostEqual(r[key],base[key]+added,places=10)
            self.assertAlmostEqual(r['totalKg'],r['gearKg']+120)
            # Split off the old stored point. The rest of the body includes
            # the deployed mass and keeps its own centre and pitch inertia.
            M = base['lowerKg']
            rest = M-stored
            part = stored+added
            c = [(M*x-stored*p)/rest for x,p in zip(base['lowerMm'],old,strict=True)]
            for i,key in enumerate(('heightKgM','depthKgM')):
                self.assertAlmostEqual(r[key],(part*new[i]-stored*old[i])/1000,places=10)
                self.assertAlmostEqual(r['lowerMm'][i],(rest*c[i]+part*new[i])/(rest+part),places=9)
            # Parallel-axis terms for combining two masses relative to their
            # shared centre. Lateral spacing contributes nothing to pitch.
            old_term = rest*stored/M*(dist(old,c)/1000)**2
            new_term = rest*part/(rest+part)*(dist(new,c)/1000)**2
            spread = part*sum(d*d for d in dims)/12
            expected = base['lowerPitchKgM2']-old_term+new_term+spread
            self.assertAlmostEqual(r['spreadKgM2'],spread,places=10)
            self.assertAlmostEqual(r['pitchKgM2'],expected,places=10)

    def test_unchanged_depth_and_changed_height(self):
        old_box = self.prior['boxes'][0]
        new_box = self.data['boxes'][0]
        self.assertEqual(old_box['centerMm'][2],new_box['centerMm'][2])
        dy = new_box['centerMm'][1]-old_box['centerMm'][1]
        self.assertLess(dy,0)
        matched = []
        for r in self.rows:
            k = r['dt'],r['addedKg']
            if k not in self.old:
                self.assertEqual(r['addedKg'],.28)
                continue
            matched.append(k)
            old = self.old[k]
            for key in ('depthKgM','heelMm','storedKg'):
                self.assertAlmostEqual(r[key],old[key],places=9)
            change = (r['addedKg']+r['storedKg'])*dy/1000
            self.assertAlmostEqual(r['heightKgM']-old['heightKgM'],change,places=10)
            self.assertGreater(r['pitchKgM2'],old['pitchKgM2'])
        self.assertCountEqual(matched,self.old.keys())

    def test_heel_with_unchanged_upper_body(self):
        original = study.read('project/nine-stock-motion.json')['static']
        m, = [v['model'] for v in study.read('project/posture-path.json')['cases']
              if (v['profile'],v['kg'])==('tall',120)]
        edge = 1000*m['sole'][0][1]
        for r in self.rows:
            s = r['static']
            for k in ('kg','case','stepMm','order','planeMm','upper','upperKg','upperInertia'):
                self.assertEqual(s[k],original[k])
            for k in ('gearKg','lowerKg','heelMm'):
                self.assertAlmostEqual(s[k],r[k],places=9)
            before = self.body[r['dt']]['totalKg']*(original['heelMm']+edge)
            after = r['totalKg']*(s['heelMm']+edge)
            self.assertAlmostEqual(after-before,1000*r['depthKgM'],places=8)


if __name__=='__main__':
    unittest.main()
