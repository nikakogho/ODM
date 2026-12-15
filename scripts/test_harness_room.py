"""Cost and weight comparisons without charging for commercial harnesses."""
import json
import unittest

from scripts import harness_room as room


def read(path):
    return json.loads((room.ROOT/path).read_bytes())


class Room(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(room.OUTPUT)

    def test_reproduction_and_unknowns(self):
        d = self.data
        self.assertEqual(d,room.report())
        self.assertEqual(d['paidUsd'],read('project/budget.json')['paid'])
        self.assertEqual((d['preferredUsd'],d['stretchUsd']),(2000,3000))
        self.assertEqual(d['carriedM'],50)
        self.assertEqual(len(d['examples']),4)
        for name in ('completeNewUsd','completeProjectUsd','installedKg','customHarnessUsd',
                     'customHarnessKg','verifiedStop','fitVerified'):
            self.assertIsNone(d[name])
        self.assertNotIn('harness',d['carriedKg'])
        self.assertEqual(sum(x['stockChecks'] for x in d['base'].values()),27)

    def test_prices(self):
        d = self.data
        for ex in d['examples']:
            self.assertEqual(set(ex['costs']),{'sale','regular','twoShort'})
            for key,row in ex['costs'].items():
                if ex['pairUsd'] is None:
                    self.assertEqual(ex['name'],'Stromag NFF 4')
                    self.assertTrue(all(v is None for v in row.values()))
                    continue
                new = 358.34+304.99+258+d['base'][key]['ropeUsd']+ex['pairUsd']
                total = new+416.29
                self.assertAlmostEqual(row['newUsd'],new)
                self.assertAlmostEqual(row['withPaidUsd'],total)
                self.assertAlmostEqual(row['preferredRoomUsd'],2000-total)
                self.assertAlmostEqual(row['stretchRoomUsd'],3000-total)
                self.assertAlmostEqual(row['withoutDriveUsd'],total-358.34)
                if ex['role']=='service':
                    self.assertGreater(row['withoutDriveUsd'],2000)
        smaller,larger,unknown,holding = d['examples']
        self.assertEqual(smaller['costs']['regular']['withPaidUsd'],2485.34)
        self.assertEqual(smaller['costs']['regular']['stretchRoomUsd'],514.66)
        self.assertEqual(larger['costs']['twoShort']['stretchRoomUsd'],-62.35)
        self.assertEqual(holding['role'],'holding')
        self.assertEqual(holding['costs']['regular']['withPaidUsd'],1912.29)
        for row in read('project/technic-budget.json')['rows']:
            result = holding['costs'][row['rope']]
            self.assertAlmostEqual(result['withPaidUsd']+row['stockUsd'],row['withHoldingPaidUsd'])

    def test_mass(self):
        d = self.data
        weights = [w for ex in d['examples'] for w in ex['weights'].values()]
        self.assertEqual(len(weights),6)
        for w in weights:
            self.assertAlmostEqual(sum(d['carriedKg'].values())+w['pairKg'],w['partialKg'])
            self.assertAlmostEqual(w['roomKg'],30-w['partialKg'])
            self.assertAlmostEqual(w['roomKg'],w['upperRoomKg']+w['lowerRoomKg'])
            self.assertEqual(w['lowerRoomKg'],2.11)
            self.assertAlmostEqual(w['upperRoomKg'],22.99-d['upperKg']-w['pairKg'])
        light,heavy = weights[:2]
        self.assertAlmostEqual(light['upperRoomKg'],1.03066)
        self.assertAlmostEqual(heavy['roomKg'],-1.85934)
        self.assertEqual(sum(w['roomKg']>0 for w in weights),2)
