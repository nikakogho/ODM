"""Check both conflicting labels against the same recorded inventory."""
import json
from math import prod
from pathlib import Path
import unittest

from scripts import nine_small_catalogue as study


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'project'/(name+'.json')).read_bytes())


class SmallCatalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()
        cls.rows = {row['litres']:row for row in cls.data['rows']}

    def test_archive_and_pair_basis(self):
        self.assertEqual(self.data,read('nine-small-catalogue'))
        self.assertEqual(self.data['sources'],study.sources())
        self.assertCountEqual([r['litres'] for r in self.data['rows']],[5,9])
        self.assertEqual(self.data['pairKg'],2*140/1000)
        self.assertEqual(self.data['netPairEur'],2*1840/100)
        self.assertEqual(self.data['grossPairEur'],2*2190/100)
        for key in ('installedKg','physicalFit','pairUsd','completeProjectUsd',
                    'resolvedLitres','packingEfficiency'):
            self.assertIsNone(self.data[key])

    def test_sources_keep_distinct_diameter_claims(self):
        inputs = read('nine-small-catalogue-inputs')
        item = inputs['skylotec']
        self.assertEqual((item['sku'],item['metres'],item['listingDiameterMm']),('ACS-0009-1',15,11))
        self.assertIsNone(item['usd'])
        for source in ('catalogueL','listingL'):
            self.assertEqual(self.rows[item[source]]['source'],source)
        other = inputs['pmi']
        self.assertIsNone(other['metresAt11mm'])
        self.assertAlmostEqual(self.data['smallerL'],other['cubicInches']*2.54**3/1000)

    def test_equal_split_and_combined_storage(self):
        runs = read('nine-inventory-runs')['rows']
        self.assertEqual(sum(r['boundedThroughS']==24 for r in runs),8)
        self.assertEqual(sum(r['boundedThroughS']==12 for r in runs),2)
        paid = min(min(r['tickLowerM'],r['reading22M'],r['minPaidM']) for r in runs)
        self.assertAlmostEqual(2*paid,read('nine-stock-scope')['coveredActiveLowerM'])
        pair_limit, = {r['maxLitres'] for r in read('nine-map-split')['rows'] if r['shape']=='common'}
        for litres,row in self.rows.items():
            # Compare one side of the 10 m example with both sides at 32 m.
            self.assertAlmostEqual(row['coveredMl'],(5-paid)*1000*litres/15)
            self.assertAlmostEqual(row['pair32L'],(32-2*paid)*litres/15)
            self.assertAlmostEqual(row['pair32L']-2*row['coveredMl']/1000,22*litres/15)
            self.assertGreater(row['pair32L'],pair_limit)
        # 5 L for 15 m projects the same rate as the earlier 15 L for 45 m.
        previous, = [r for r in read('nine-offset-space')['rows'] if r['basis']=='Petzl BUCKET 15']
        self.assertAlmostEqual(self.rows[5]['coveredMl'],previous['coveredMl'])
        self.assertAlmostEqual(self.rows[9]['coveredMl']/self.rows[5]['coveredMl'],9/5)

    def test_opposite_signs_using_box_dimensions(self):
        geometry = read('nine-lower-offset')
        guarded, = [r for r in geometry['rows'] if r['mask']=='guarded']
        for key,boxes in [('roomMl',geometry['representative']),('guardedRoomMl',guarded['boxes'])]:
            self.assertEqual(len(boxes),2)
            for box in boxes:
                per_side = prod(2*h for h in box['halfMm'])/1000
                for row in self.rows.values():
                    self.assertAlmostEqual(row[key]+row['coveredMl'],per_side)
            self.assertGreater(self.rows[5][key],0)
            self.assertLess(self.rows[9][key],0)


if __name__=='__main__':
    unittest.main()
