"""Compare the 32 m model with both prior inventories without replaying motion."""
import unittest

import numpy as np

from scripts import nine_range_motion as study, test_nine_tall as prior


def joint_moments(body):
    """Mass, first moments and diagonal inertia about the fixed lower joint."""
    kg = body['lowerKg']
    centre = np.array(body['lowerCentre'])
    inertia = [moment+kg*sum(centre[j]**2 for j in range(3) if j!=i)
               for i,moment in enumerate(body['lowerInertia'])]
    return np.array([kg,*(kg*centre),*inertia])


class RangeMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.static = cls.data['static']
        cls.rows = cls.data['rows']
        cls.inventory_50 = {r['dt']:r for r in study.read('project/nine-tall-motion.json')['rows']
                            if r['kg']==120}
        stock = study.read('project/nine-stock-motion.json')
        cls.inventory_10 = {r['dt']:r for r in stock['rows']}
        cls.static_10 = stock['static']
        cls.before, = [r for r in study.read('project/nine-tall.json')['rows']
                       if r['kg']==120 and r['case']=='revised']

    def test_matched_controls(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertCountEqual(self.data['control'],list(self.inventory_50.values()))
        for key in ('physicalFit','rangeValidated','requiredReserveM'):
            self.assertIsNone(self.data[key])
        self.assertCountEqual([r['dt'] for r in self.rows],(.00025,.0005))
        for dt in (.00025,.0005):
            self.assertEqual(self.inventory_50[dt]['summary']['stop'],'No unique final equilibrium')
            self.assertEqual(self.inventory_10[dt]['summary']['stage'],'complete')
        runs = [*self.inventory_50.values(),*self.inventory_10.values(),*self.rows]
        for key in ('rawHash','ascentHash'):
            hashes = [r[key] for r in runs]
            self.assertEqual(len(set(hashes)),6)
            for digest in hashes:
                self.assertRegex(digest,r'^[0-9a-f]{64}$')

    def test_mass_and_joint_moments(self):
        kg_per_m = study.read('project/nine-stock.json')['kgPerM']
        saved = (50-32)*kg_per_m
        self.assertAlmostEqual(saved,1.476)
        self.assertAlmostEqual(self.data['savedKg'],saved)
        self.assertAlmostEqual(self.static['gearKg'],self.before['gearKg']-saved)
        for r in self.rows:
            small, large = self.inventory_10[r['dt']], self.inventory_50[r['dt']]
            b = r['body']
            self.assertEqual(r['kg'],120)
            for key in ('case','order','stepMm','planeMm','matchM','referenceM','gearKg'):
                self.assertEqual(r[key],self.static[key])
            self.assertAlmostEqual(b['movingKg'],120+r['gearKg'])
            self.assertEqual(b['totalKg'],b['movingKg'])
            self.assertAlmostEqual(b['lowerKg'],self.static['lowerKg'])
            for other,metres in [(small,10),(large,50)]:
                self.assertAlmostEqual(r['gearKg']-other['gearKg'],(32-metres)*kg_per_m)
                for key in ('upperKg','upperCentre','upperInertia','capacityAh','ratio'):
                    np.testing.assert_allclose(b[key],other['body'][key],atol=1e-11,rtol=0)
            # At a fixed origin, both moments vary linearly with the point mass.
            # This says nothing about linearity of the resulting trajectory.
            f = (32-10)/(50-10)
            expected = (1-f)*joint_moments(small['body'])+f*joint_moments(large['body'])
            np.testing.assert_allclose(joint_moments(b),expected,atol=1e-10,rtol=0)

    def test_static_reference(self):
        s = self.static
        self.assertEqual((s['kg'],s['order'],s['planeMm'],s['stepMm']),(120,'LBD',160,10))
        self.assertIsNone(s['stop'])
        self.assertAlmostEqual(s['start']['paidMm'],self.before['start']['paidMm'])
        self.assertAlmostEqual(self.before['start']['loadN']-s['start']['loadN'],1.476*9.80665)
        self.assertEqual(s['full']['loadN'],0)
        self.assertEqual(self.static_10['outbound']['targetStop'],'No stationary contact')
        self.assertIsNone(self.before['outbound']['targetStop'])
        self.assertEqual(s['outbound']['mode'],'stick')
        self.assertEqual(s['outbound']['targetStop'],'No unique final equilibrium')
        self.assertIsNone(s['outbound']['finalEstimateMm'])
        for direction in ('outbound','reverse'):
            for step,p in zip((.01,.005),s[direction]['pitch'],strict=True):
                self.assertEqual((p['stepDeg'],p['roots'],p['feasible']),(step,1,1))
                self.assertTrue(p['uniqueWithWall'])
        self.assertEqual(s['reverse']['mode'],'stick')
        self.assertIsNone(s['reverse']['targetStop'])
        self.assertAlmostEqual(s['reverse']['paidMm'],s['referenceM']*1000)
        self.assertAlmostEqual(s['reverse']['loadN'],.005*(120+s['gearKg'])*9.80665)
        self.assertGreater(s['reverse']['wallN'],0)

    def test_inventory_bound(self):
        for r in self.rows:
            lo,hi = r['paidRangeM']
            self.assertEqual(r['availableEachM'],16.)
            self.assertTrue(0<lo<hi<=16.)
            self.assertAlmostEqual(r['events'][0]['loadN'],self.static['start']['loadN'],delta=1e-6)
            for sample in (self.static['start'],r['reading']):
                self.assertTrue(lo-1e-10<=sample['paidMm']/1000<=hi+1e-10)

    def test_return_and_weaker_wall_contact(self):
        for r in self.rows:
            summary,dt = r['summary'],r['dt']
            self.assertEqual(summary['stage'],'complete')
            self.assertIsNone(summary['stop'])
            self.assertEqual(len(summary['gaps']),2)
            self.assertEqual(r['pause']['count'],round(1/dt)+1)
            wall = r['pause']['minWallN']
            self.assertTrue(0<wall<self.inventory_10[dt]['pause']['minWallN'])
            check = r['positionCheck']
            self.assertAlmostEqual(check['staticReverse']['finalPaidMm'],
                                   self.static['reverse']['finalEstimateMm'])
            for key in ('actual','inferred'):
                good, = [p for p in check[key] if not p['reasons']]
                self.assertEqual(good['mode'],'flat')
                self.assertGreater(good['wallN'],0)
                rear, = [p for p in check[key] if p['mode']=='rear']
                self.assertEqual((rear['wallN'],rear['reasons']),(0,['off wall']))
            candidate, = [p for p in r['reading']['targets'] if not p['reasons']]
            self.assertEqual(candidate['rowsLoaded'],1)
            self.assertAlmostEqual(candidate['paidMm'],r['reading']['estimateMm'])
            flat, = [p for p in check['inferred'] if p['mode']=='flat']
            self.assertAlmostEqual(flat['wallN'],sum(candidate['pose']['rows']))

    test_steps_and_interruptions = prior.TallMotion.test_steps_and_interruptions


if __name__=='__main__':
    unittest.main()
