"""Offline checks of the lighter inventory against the strict tall controls."""
import unittest

import numpy as np

from scripts import nine_stock_motion as study, test_nine_tall as prior


class StockMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.static = cls.data['static']
        cls.rows = cls.data['rows']
        cls.control = {r['dt']:r for r in study.read('project/nine-tall-motion.json')['rows']
                       if r['kg']==120}
        cls.before, = [r for r in study.read('project/nine-tall.json')['rows']
                       if r['kg']==120 and r['case']=='revised']

    def test_strict_controls(self):
        self.assertEqual(self.data['sources'],study.sources())
        for key in ('physicalFit','rangeValidated','requiredReserveM'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual(self.data['control'],list(self.control.values()))
        self.assertCountEqual(self.control,(.00025,.0005))
        self.assertCountEqual([r['dt'] for r in self.rows],self.control)
        matrix = [r for r in study.read('project/nine-return-matrix.json')['rows']
                  if r['kg']==120 and r['shape']=='tall' and not r['diagnostic']]
        self.assertCountEqual([r['stepMs'] for r in matrix],(.25,.5))
        for row in matrix:
            s = self.control[row['stepMs']/1000]['summary']
            self.assertEqual((s['endS'],s['stop']),(22.,'No unique final equilibrium'))
            self.assertEqual(s['freeMs'],row['freeMs'])
            self.assertIsNone(row['minWallN'])
        for key in ('rawHash','ascentHash'):
            hashes = [r[key] for r in [*self.control.values(),*self.rows]]
            self.assertEqual(len(set(hashes)),4)
            for digest in hashes:
                self.assertRegex(digest,r'^[0-9a-f]{64}$')

    def test_reconstitute_original_body(self):
        saved = (50-10)*study.read('project/nine-stock.json')['kgPerM']
        self.assertAlmostEqual(saved,3.28)
        self.assertAlmostEqual(self.data['savedKg'],saved)
        ref, = [r['model'] for r in study.read('project/posture-path.json')['cases']
                if r['kg']==120 and r['profile']=='tall']
        point = np.array([0.,*ref['lower']])
        for r in self.rows:
            old = self.control[r['dt']]['body']
            b = r['body']
            self.assertEqual(r['kg'],120)
            for key in ('case','stepMm','planeMm','order','matchM','referenceM','gearKg'):
                self.assertEqual(r[key],self.static[key])
            for key in ('ratio','capacityAh','upperCentre','upperInertia','upperKg'):
                np.testing.assert_allclose(b[key],old[key],atol=1e-11,rtol=0)
            for key in ('lowerKg','movingKg','totalKg'):
                self.assertAlmostEqual(b[key]+saved,old[key])
            self.assertAlmostEqual(b['movingKg'],120+r['gearKg'])
            self.assertAlmostEqual(b['lowerKg'],self.static['lowerKg'])
            centre = np.array(b['lowerCentre'])
            origin = np.array(old['lowerCentre'])
            np.testing.assert_allclose(centre*b['lowerKg']+point*saved,
                                       origin*old['lowerKg'],atol=1e-11,rtol=0)
            # Add the point back, summing perpendicular distances axis by axis.
            for i,inertia in enumerate(b['lowerInertia']):
                self.assertGreater(inertia,0)
                restored = inertia + sum(b['lowerKg']*(centre[j]-origin[j])**2+
                                         saved*(point[j]-origin[j])**2 for j in range(3) if j!=i)
                self.assertAlmostEqual(restored,old['lowerInertia'][i],places=10)

    def test_direction_matters(self):
        s = self.static
        self.assertIsNone(s['stop'])
        self.assertEqual((s['kg'],s['order'],s['planeMm'],s['stepMm']),(120,'LBD',160,10))
        self.assertAlmostEqual(s['gearKg'],self.before['gearKg']-3.28)
        self.assertAlmostEqual(s['start']['paidMm'],self.before['start']['paidMm'])
        self.assertAlmostEqual(self.before['start']['loadN']-s['start']['loadN'],3.28*9.80665)
        self.assertEqual(s['full']['loadN'],0)
        self.assertEqual(self.before['outbound']['mode'],'stick')
        self.assertEqual(s['outbound']['mode'],'slide')
        self.assertEqual(s['outbound']['targetStop'],'No stationary contact')
        self.assertEqual(s['reverse']['mode'],'stick')
        self.assertIsNone(s['reverse']['targetStop'])
        for state in (s['outbound'],s['reverse']):
            self.assertEqual(state['lineShare'],.995)
            self.assertAlmostEqual(state['loadN'],.005*(120+s['gearKg'])*9.80665)
            self.assertGreater(state['wallN'],0)
            for step,p in zip((.01,.005),state['pitch'],strict=True):
                self.assertEqual(p['stepDeg'],step)
                self.assertTrue(p['uniqueWithWall'])

    def test_inventory_bounds(self):
        for r in self.rows:
            lo,hi = r['paidRangeM']
            self.assertEqual(r['availableEachM'],5.)
            self.assertTrue(0<lo<hi<=5.)
            self.assertAlmostEqual(r['events'][0]['loadN'],self.static['start']['loadN'],delta=1e-6)
            for sample in (self.static['start'],r['reading']):
                self.assertTrue(lo-1e-10<=sample['paidMm']/1000<=hi+1e-10)

    def test_strict_return(self):
        for r in self.rows:
            s = r['summary']
            self.assertIsNone(s['stop'])
            self.assertEqual(s['stage'],'complete')
            self.assertGreater(s['freeMs'],0)
            self.assertEqual(r['pause']['count'],round(1/r['dt'])+1)
            self.assertGreater(r['pause']['minWallN'],0)
            check = r['positionCheck']
            self.assertAlmostEqual(check['staticReverse']['finalPaidMm'],
                                   self.static['reverse']['finalEstimateMm'])
            for key in ('inferred','actual'):
                flat, = [p for p in check[key] if not p['reasons']]
                self.assertEqual(flat['mode'],'flat')
                self.assertGreater(flat['wallN'],0.)
                before = self.control[r['dt']]['positionCheck'][key]
                self.assertEqual([p['reasons'] for p in before],[['off wall'],['off wall']])
            candidate, = [p for p in r['reading']['targets'] if not p['reasons']]
            self.assertEqual(candidate['rowsLoaded'],1)
            self.assertAlmostEqual(candidate['paidMm'],r['reading']['estimateMm'])

    test_steps_and_interruptions = prior.TallMotion.test_steps_and_interruptions


if __name__=='__main__':
    unittest.main()
