"""Reconstruct each partial subtotal in cents from the dated price inputs."""
from decimal import Decimal
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest

from scripts import nine_cost_room as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    path = ROOT/'project'/(name+'.json')
    return json.loads(path.read_bytes(), parse_float=Decimal)


def cents(usd):
    return round(100*usd)


class CostRoom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT/study.OUTPUT).read_bytes())
        cls.rows = {(r['drive'],r['rope'],r['count']): r for r in cls.data['rows']}

    def test_archive_and_scope(self):
        self.assertEqual(self.data,study.report())
        self.assertEqual(self.data['sources'],study.sources())
        for name,digest in self.data['sources'].items():
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        self.assertEqual(len(self.data['rows']),16)
        self.assertCountEqual(self.rows,product(('replacement','reuse'),('regular','sale'),range(4)))
        for key in ('completeProjectUsd','completeNewUsd','fitVerified','customHarnessUsd',
                    'installedKg','matchingHardware'):
            self.assertIsNone(self.data[key])

    def test_missing_or_repeated_measurement(self):
        # Change the matching subtotal too so this tests scope independently.
        for count in (0,2):
            data = read('cost-options')
            option = data['options'][0]
            item = option['items'][0]
            option['subtotal'] += (count-item['qty'])*item['unit']
            item['qty'] = count
            with self.assertRaises(ValueError):
                study.measurement(data)

    def test_rebuild_from_line_items(self):
        budget,prefs = read('budget'),read('budget-preferences')
        paid = sum(cents(r['paid']) for r in budget['inventory'])
        self.assertEqual((paid,cents(budget['paid'])),(41629,41629))
        self.assertTrue(prefs['includesPastSpending'])
        preferred,stretch = cents(prefs['preferredTotal']),cents(prefs['stretchTotal'])
        self.assertEqual((self.data['paidUsd'],self.data['preferredUsd'],self.data['stretchUsd']),
                         (paid/100,preferred/100,stretch/100))
        joint,drive = read('joint-inputs'),read('drive-inputs')
        fx = joint['fx']
        usd = Decimal(fx['usdPerEur'])
        # Convert the pair before rounding to match the original price comparison.
        pair = cents(2*joint['actuator']['unitCny']*usd/Decimal(fx['cnyPerEur']))
        reuse = 2*cents(read('price-inputs')['gear']['unitUsd'])
        brake, = [r for r in read('stop-room-inputs')['examples'] if r['name']=='BFK458-12N']
        brakes = cents(2*brake['unitEur']*usd)
        power = cents(joint['pack']['usd'])
        limiters = drive['units']*cents(drive['limiter']['usd'])
        self.assertEqual((pair,reuse,brakes,power,limiters),(35834,47998,87277,30499,25800))
        example, = [r for r in read('cost-options')['options'] if r['name']=='Reuse motor and controller']
        extra = sum(r['qty']*cents(r['unit']) for r in example['items'])
        self.assertEqual((extra,self.data['measurementUsd']),(15500,155))
        sizes,chart = read('technic-inputs')['sizes'],read('harness-height')['charts']['expert']
        for (drive,rope,n),row in self.rows.items():
            with self.subTest(drive=drive,rope=rope,n=n):
                line = cents(joint['longStock'][rope+'Usd'])
                self.assertEqual(row['lineUsd'],line/100)
                self.assertEqual(row['driveUsd'],(pair if drive=='replacement' else reuse)/100)
                parts = (pair if drive=='replacement' else reuse)+line+brakes+power+limiters
                if n:
                    best = chart['best'][str(n)]
                    subset, = best['subsets']
                    self.assertEqual(row['sizes'],subset)
                    stock = sum(cents(sizes[k]['usd']) for k in subset)
                    self.assertEqual(row['stockUsd'],stock/100)
                    self.assertEqual(row['outside'],best['excluded_n'])
                    parts += stock
                else:
                    self.assertIsNone(row['stockUsd'])
                    self.assertIsNone(row['outside'])
                    self.assertIsNone(row['sizes'])
                for scenario,new in ((row,parts),(row['withMeasurement'],parts+extra)):
                    total = new+paid
                    self.assertEqual(scenario['listedNewUsd'],new/100)
                    self.assertEqual(scenario['listedWithPaidUsd'],total/100)
                    self.assertEqual(scenario['preferredRoomUsd'],(preferred-total)/100)
                    self.assertEqual(scenario['stretchRoomUsd'],(stretch-total)/100)
                    self.assertEqual(scenario['powerAndOmissionsUsd'],(stretch-total+power)/100)
                    self.assertEqual(scenario['brakeAndOmissionsUsd'],(stretch-total+brakes)/100)
                    self.assertEqual(scenario['preferredBrakeAndOmissionsUsd'],(preferred-total+brakes)/100)

    def test_borderline_cases(self):
        rows = self.rows
        self.assertEqual(rows['replacement','regular',2]['withMeasurement']['stretchRoomUsd'],9.68)
        self.assertEqual(rows['replacement','regular',3]['stretchRoomUsd'],-10.31)
        self.assertEqual(rows['replacement','sale',3]['stretchRoomUsd'],44.68)
        self.assertEqual(rows['replacement','sale',3]['withMeasurement']['stretchRoomUsd'],-110.32)
        self.assertEqual(rows['reuse','sale',3]['stretchRoomUsd'],-76.96)


if __name__=='__main__':
    unittest.main()
