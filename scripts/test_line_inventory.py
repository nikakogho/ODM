"""Check full stock sensitivity independently of the movement calculation."""
import unittest
from scripts import line_inventory as l


class LineInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = l.READ(l.OUTPUT)

    def test_frames(self):
        self.assertEqual(self.d['sources'],l.sources())
        self.assertEqual(self.d['eachM'],25)
        for name,path in [('original',l.run.OUTPUT),('slower',l.slower.trial.OUTPUT)]:
            records = self.d['results'][name]
            self.assertEqual(len(records),12)
            runs = [r for p in l.READ(path)['pairs'] for r in p['runs']]
            for record,r in zip(records,runs,strict=True):
                self.assertEqual(record['count'],r['sampled']['count'])
                self.assertLess(record['errorM'],1e-8)
                self.assertTrue(0<record['maxPaidM']<3)
                for key in ('mode','kg','dt'):
                    self.assertEqual(record[key],r[key])

    def test_mass_and_stock(self):
        inv = self.d['inventory']
        self.assertEqual(inv,l.inventory(25))
        self.assertEqual((inv['stockM'],inv['shortfallM']),(45.72,4.28))
        self.assertAlmostEqual(inv['extraKg'],.82)
        self.assertAlmostEqual(inv['allBelowKg'],2.11+.8+50*.082)
        self.assertEqual(self.d['limits']['allocated']['excessKg'],.82)
        self.assertEqual(self.d['limits']['reference']['excessKg'],1.01)
        for new,old in zip(inv['rows'],l.READ('project/geared-screen.json')['integrated'],strict=True):
            self.assertEqual(new['seller'],old['seller'])
            self.assertAlmostEqual(new['partialKg'],old['dryKg']+50*.082)
            self.assertAlmostEqual(new['room25Kg'],25-new['partialKg'])
            self.assertAlmostEqual(new['room30Kg'],30-new['partialKg'])
            self.assertEqual(new['room25Kg']<0,old['ratedNm'] is not None)
            self.assertAlmostEqual(new['twoStockNewUsd'],old['prices'][0]['newUsd']+209.95)
            self.assertAlmostEqual(new['twoStockWithPaidUsd'],new['twoStockNewUsd']+416.29)
            self.assertIsNone(new['installedKg'])
            self.assertIsNone(new['completeUsd'])
