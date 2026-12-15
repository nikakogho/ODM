import unittest
import json
from scripts import small_brake as s


class SmallerBrakes(unittest.TestCase):
    def test_replay(self):
        d = s.report()
        self.assertEqual(d,json.loads((s.ROOT/s.OUTPUT).read_bytes()))
        self.assertEqual(d['smallerAtPriorRating'],[])
        self.assertEqual(d['rows'][1]['savingUsd'],200.41)
        self.assertEqual(d['rows'][1]['costs']['regular']['newUsd'],1868.64)
        self.assertEqual(d['rows'][1]['costs']['regular']['withPaidUsd'],2284.93)
        self.assertEqual(d['rows'][1]['weights']['listing']['roomKg'],.14066)
        self.assertEqual(d['rows'][3]['weights']['catalogue']['upperRoomKg'],-.96934)
        self.assertEqual(d['rows'][-1]['flags'],['holding'])
        for row in d['rows'][2:]:
            self.assertIsNone(row['pairUsd'])
            self.assertIsNone(row['costs']['regular']['withPaidUsd'])
        self.assertIsNone(d['completeProjectUsd'])
