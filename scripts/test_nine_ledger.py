"""Check that alternative parts, purchased stock and prior spending stay separate."""
from copy import deepcopy
import unittest

from scripts import nine_ledger as audit


class EquipmentLedger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = audit.b.read(audit.OUTPUT)
        cls.data = {name:audit.b.read('project/'+name+'.json') for name in audit.FILES}
        cls.frames = audit.frame_rows(cls.data)
        cls.items = audit.common_items(cls.data)

    def test_identity(self):
        self.assertEqual(self.result['sources'],audit.sources())
        self.assertEqual(self.result['frames'],self.frames)
        self.assertEqual(self.result['comparisons'],audit.comparisons(self.data,self.frames,self.items))
        self.assertEqual({r['motor'] for r in self.result['engine']},{'Flipsky 63100'})
        self.assertEqual({r['packAh'] for r in self.result['engine']},{9})
        self.assertEqual(self.result['pricedPackNominalAh'],5)
        self.assertEqual(self.result['boxedDrive'],'RobStride RS04')
        self.assertEqual(len(self.result['engine']),3)
        for k in ('customHarnessKg','customHarnessUsd','installedKg','completeNewUsd',
                  'completeProjectUsd','matchingHardware'):
            self.assertIsNone(self.result[k])
        self.assertIsNone(self.result['shared']['rollers']['newUsd'])

    def test_allowance(self):
        self.assertEqual(self.result['harnessAllowanceKg'],2.11)
        self.assertEqual(len(self.frames),9)
        for row in self.frames:
            self.assertAlmostEqual(row['lowerKg'],row['frameKg']+4.1+.8+2.11)
            self.assertAlmostEqual(row['upperKg'],19.3+row['unassignedUpperKg'])
            self.assertAlmostEqual(row['upperKg']+row['lowerKg'],30)
        for case in self.result['comparisons']:
            expected = [30-(2+.8+2.5+4.96+4.1+frame['frameKg']+kg+case['brakeKg'])
                        for frame in self.frames for kg in case['driveKg']]
            self.assertEqual(len(expected),case['combinations'])
            for i,v in enumerate((min(expected),max(expected))):
                self.assertAlmostEqual(case['beforeHarnessRoomKg'][i],v,6)
                self.assertAlmostEqual(case['afterReferenceRoomKg'][i],v-1.725,6)
        base,seller,reuse,both = self.result['comparisons']
        self.assertGreater(base['beforeHarnessRoomKg'][0],2.30)
        self.assertLess(seller['beforeHarnessRoomKg'][1],-2.68)
        self.assertLess(reuse['beforeHarnessRoomKg'][1],-2.84)
        self.assertLess(both['beforeHarnessRoomKg'][1],-7.84)

    def test_cost(self):
        for case in self.result['comparisons']:
            drive = 35834 if case['drive']=='replacement' else 47998
            expected = drive+30499+25800+27495+87277
            self.assertEqual(case['listedNewUsd'],expected/100)
            self.assertEqual(case['withPaidUsd'],(expected+41629)/100)
            self.assertEqual(case['preferredLeftUsd'],(200000-41629-expected)/100)
            self.assertEqual(case['stretchLeftUsd'],(300000-41629-expected)/100)

    def test_detect_mixed_inventory(self):
        data = deepcopy(self.data)
        data['joint-cost']['longStockM'] = 45.72
        with self.assertRaises(ValueError):
            audit.common_items(data)
        data = deepcopy(self.data)
        data['layout-split']['ledger']['oldHarnessKg'] = 0
        with self.assertRaises(ValueError):
            audit.frame_rows(data)
        data = deepcopy(self.data)
        data['budget']['paid'] = 0
        with self.assertRaises(ValueError):
            audit.comparisons(data,self.frames,self.items)
