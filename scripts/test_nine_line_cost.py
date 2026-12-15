"""Cross-check absolute line history and a single purchase substitution."""
from hashlib import sha256
from itertools import accumulate, product
import json
from pathlib import Path
import unittest

from scripts import nine_line_cost as study


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/'tmp/duty-525'


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


def starts():
    def revised(name):
        row, = [r for r in read(name)['rows']
                if (r['order'],r['stepMm'],r['planeMm'])==('LBD',10,155)]
        return row
    return {60:revised('nine-row-frame')['paidM'],
            120:revised('nine-row-heavy')['start']['paidMm']/1000}


class LineInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.start = starts()

    def test_reference_and_scope(self):
        self.assertEqual(self.data['sources'],study.sources())
        for k in ('completeProjectUsd','completeNewUsd','requiredInventoryM','physicalFit','shorterMotion'):
            self.assertIsNone(self.data[k])
        self.assertEqual(self.data['paidUsd'],416.29)
        rows = self.data['rows']
        self.assertCountEqual([(r['kg'],r['dt']) for r in rows],product((60,120),(.00025,.0005)))
        old = {(r['kg'],r['dt']):r for r in read('nine-duty')['rows']}
        for r in rows:
            ref = old[r['kg'],r['dt']]
            for key in ('rawHash','dutyHash'):
                self.assertEqual(r[key],ref[key])
            self.assertEqual(r['steps'],ref['full']['steps'])
            self.assertEqual(r['steps']*r['dt'],24.)
            self.assertEqual(r['availableEachM'],read('line-inventory')['eachM'])
            self.assertEqual(r['radiusM'],read('nine-power')['model']['radiusM'])
            self.assertAlmostEqual(r['startPaidM'],self.start[r['kg']],places=10)
            self.assertAlmostEqual(r['maxPaidM'],r['startPaidM'],places=10)
            minimum = 2.7015749 if r['kg']==60 else 2.6993624
            self.assertAlmostEqual(r['minPaidM'],minimum,places=6)
            self.assertLess(r['maxPaidM'],r['availableEachM'])
            self.assertLess(r['maxTraceErrorMm'],1e-6)
            self.assertLess(r['readingErrorMm'],1e-6)
            self.assertEqual(r['maxTick'],0)

    def test_one_purchase_even_when_carried_amount_changes(self):
        base, = [r for r in read('nine-cost-room')['rows']
                 if (r['drive'],r['rope'],r['count'])==('replacement','regular',0)]
        stock = read('joint-inputs')['longStock']
        short = read('system-inputs')['line']
        product_price = read('nine-thermal')['price']['pairUsd']
        self.assertEqual((product_price,base['driveUsd']),(510,358.34))
        delta = round(100*product_price)-round(100*base['driveUsd'])
        cases = {(60.96,50):stock['regularUsd'], (45.72,45.72):short['usd'],
                 (45.72,40):short['usd']}
        self.assertCountEqual([(r['stockM'],r['carriedM']) for r in self.data['costs']],cases.keys())
        for r in self.data['costs']:
            price = cases[r['stockM'],r['carriedM']]
            new = round(100*base['listedNewUsd'])-round(100*base['lineUsd'])+round(100*price)
            self.assertEqual(r['lineUsd'],price)
            self.assertAlmostEqual(r['oldShortfallM'],max(50-r['stockM'],0))
            self.assertAlmostEqual(r['lineKg'],r['carriedM']*.082)
            for costs,subtotal in ((r,new),(r['productPageDrive'],new+delta)):
                total = subtotal+41629
                self.assertEqual(costs['listedNewUsd'],subtotal/100)
                self.assertEqual(costs['listedWithPaidUsd'],total/100)
                self.assertEqual(costs['preferredRoomUsd'],(200000-total)/100)
                self.assertEqual(costs['stretchRoomUsd'],(300000-total)/100)

    @unittest.skipUnless((RAW/'identity.json').is_file(),'Optional local #525 traces unavailable')
    def test_raw_ticks_from_reading(self):
        for row in self.data['rows']:
            kg,dt = row['kg'],row['dt']
            step = round(dt*1e6)
            duty = (RAW/f'duty-{kg}-{step}.json').read_bytes()
            raw = (RAW/f'{kg}-slower/revised-{step}.json').read_bytes()
            self.assertEqual(sha256(duty).hexdigest(),row['dutyHash'])
            self.assertEqual(sha256(raw).hexdigest(),row['rawHash'])
            result = json.loads(raw)['result']
            # Anchor at the directly observed position and reconstruct both
            # directions independently of the generator's initial position.
            angles = [tick[1] for tick in json.loads(duty)]
            at = round(22/dt)
            reading = result['observed']['paidMm']/1000
            earlier = list(accumulate((.03*a for a in reversed(angles[:at])),initial=reading))
            later = list(accumulate((-.03*a for a in angles[at:]),initial=reading))
            paid = earlier[:0:-1]+later
            self.assertEqual(len(paid),row['steps']+1)
            self.assertAlmostEqual(paid[0],self.start[kg],places=10)
            self.assertEqual(paid.index(min(paid)),row['minTick'])
            self.assertAlmostEqual(max(paid),row['maxPaidM'],places=10)
            self.assertAlmostEqual(min(paid),row['minPaidM'],places=10)
            trace = result['trip']['trace']
            self.assertEqual(len(trace),241)
            sampled = []
            for state in trace:
                absolute = self.start[kg]-state['actualMm']/1000
                sampled.append(absolute)
                self.assertAlmostEqual(absolute,paid[round(state['s']/dt)],places=10)
            self.assertGreater(min(sampled),min(paid))


if __name__=='__main__':
    unittest.main()
