"""Offline checks for capacity comparisons using the four short-body traces."""
from hashlib import sha256
from math import pi
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import nine_packspace as study


ROOT = Path(__file__).resolve().parents[1]


class PackSpace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.examples = cls.data['examples']
        cls.spec = study.read(study.INPUT)['examples']
        cls.line = study.read('project/nine-line-cost.json')
        cls.volume = study.read('project/nine-volume.json')

    def test_sources_and_scope(self):
        self.assertEqual(self.data,study.report())
        self.assertEqual(self.data['sources'],study.sources())
        for path in (study.INPUT,'project/nine-volume.json','project/nine-line-cost.json'):
            self.assertEqual(self.data['sources'][path],sha256((ROOT/path).read_bytes()).hexdigest())
        for key in ('installedKg','installedL','efficiency','physicalFit','completeProjectUsd','completeNewUsd'):
            self.assertIsNone(self.data[key])
        self.assertIn(len(self.examples),(2,3))
        self.assertEqual(len({r['name'] for r in self.spec}),len(self.spec))
        self.assertCountEqual([r['name'] for r in self.examples],[r['name'] for r in self.spec])
        for item in self.examples:
            source, = [r for r in self.spec if r['name']==item['name']]
            for field in ('litres','diameterMm','metres','emptyKg','usd','source','otherContents'):
                self.assertEqual(item[field],source[field])
        for litres,length in ((15,45),(30,115)):
            item, = [r for r in self.examples if (r['litres'],r['metres'],r['diameterMm'])
                     ==(litres,length,11)]
            self.assertIn('petzl',item['source'].lower())
        for example in self.examples:
            if '430205' in example['name']:
                self.assertIsNone(example['emptyKg'])
                self.assertEqual((example['litres'],example['metres'],example['diameterMm']),(29,76,11))

    def test_unknown_price_and_diameter_mismatch(self):
        original = study.read
        item = dict(self.spec[0],usd=None,emptyKg=None)
        def altered(path):
            return dict(examples=[item]) if path==study.INPUT else original(path)
        with patch.object(study,'read',side_effect=altered):
            row, = study.report()['examples']
            self.assertIsNone(row['oneBag'])
            self.assertIsNone(row['emptyKg'])
            item['diameterMm'] = 12.5
            with self.assertRaises(ValueError):
                study.report()

    def test_scaled_capacity_against_raw_length_extremes(self):
        shortest = min(r['minPaidM'] for r in self.line['rows'])
        longest = max(r['maxPaidM'] for r in self.line['rows'])
        diameter = self.volume['diameterMm']
        self.assertEqual(diameter,11)
        for item in self.examples:
            radius_m = item['diameterMm']/2000
            ideal = pi*radius_m**2*item['metres']*1000
            self.assertAlmostEqual(item['idealL'],ideal)
            self.assertAlmostEqual(item['factor'],item['litres']/ideal)
            self.assertCountEqual([p['carriedM'] for p in item['projects']],[50,45.72,40])
            # Scale the label directly by volume ratio. Both active spans are
            # subtracted from carried length, never from purchased stock.
            unit = item['litres']/item['metres']*(diameter/item['diameterMm'])**2
            for project in item['projects']:
                length = project['carriedM']
                ref, = [r for r in self.volume['rows'] if r['carriedM']==length]
                for key,paid,volume in [('minL',longest,'minReserveL'),('maxL',shortest,'maxReserveL')]:
                    self.assertAlmostEqual(project[key],unit*(length-2*paid))
                    self.assertAlmostEqual(project[key],item['factor']*ref[volume])
                self.assertTrue(0<project['minL']<project['maxL'])

    def test_add_one_price_only(self):
        base, = [r for r in self.line['costs'] if r['carriedM']==50]
        self.assertEqual(base['listedNewUsd'],2069.05)
        for item in self.examples:
            amount = item['oneBag']
            if item['usd'] is None:
                self.assertIsNone(amount)
                continue
            self.assertGreater(item['usd'],0)
            extra = round(item['usd']*100)
            new = 206905+extra
            total = new+41629
            self.assertEqual(amount['listedNewUsd'],new/100)
            self.assertEqual(amount['listedWithPaidUsd'],total/100)
            self.assertEqual(amount['preferredRoomUsd'],(200000-total)/100)
            self.assertEqual(amount['stretchRoomUsd'],(300000-total)/100)


if __name__=='__main__':
    unittest.main()
