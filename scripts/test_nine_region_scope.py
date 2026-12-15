"""Cross-check the stored inventory directly against the four archived controls."""
from hashlib import sha256
import unittest

from scripts import nine_region_scope as study


class RegionScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.controls = {}
        for shape,name in [('short','short-stock'),('tall','stock-motion')]:
            for row in study.read('project/nine-'+name+'.json')['rows']:
                cls.controls[shape,row['kg'],row['dt']] = row

    def test_sources(self):
        pins = self.report['sources']
        self.assertEqual(pins,study.sources())
        self.assertTrue({'project/nine-short-stock.json','project/nine-stock-motion.json',
                         'project/nine-packspace-inputs.json','project/system-inputs.json'}<=pins.keys())
        for path,digest in pins.items():
            self.assertEqual(sha256((study.ROOT/path).read_bytes()).hexdigest(),digest,path)

    def test_control_identity(self):
        site = study.read('project/nine-site-stock.json')['rows']
        expected = {(shape,kg,dt) for shape,kg in [('short',60),('tall',120)] for dt in (.00025,.0005)}
        self.assertEqual(set(self.controls),expected)
        rows = self.report['rows']
        self.assertCountEqual([(r['shape'],r['kg'],r['dt']) for r in rows],expected)
        self.assertEqual(len({r['rawHash'] for r in rows}),4)
        for r in rows:
            src = self.controls[r['shape'],r['kg'],r['dt']]
            self.assertEqual((src['case'],src['order'],src['stepMm']),('revised','LBD',10))
            self.assertEqual(src['availableEachM'],5)
            self.assertIsNone(src['summary']['stop'])
            self.assertEqual((src['summary']['stage'],src['summary']['endS']),('complete',24))
            self.assertAlmostEqual(src['body']['totalKg'],r['kg']+src['gearKg'])
            self.assertEqual(r['rawHash'],src['rawHash'])
            check, = [v for v in site if v['controlHash']==r['rawHash']]
            self.assertEqual((r['dt'],r['shape'],r['gearKg']),(check['dt'],check['shape'],src['gearKg']))
            self.assertEqual(r['lowerKg'],src['body']['lowerKg'])
            self.assertAlmostEqual(r['storedKg']['minimum'],check['offWearerKg'],places=12)
            self.assertEqual(r['paidRangeM'],src['paidRangeM'])
            self.assertAlmostEqual(1000*r['paid22M'],src['reading']['paidMm'],places=9)
            self.assertTrue(0<r['paidRangeM'][0]<r['paid22M']<r['paidRangeM'][1]<5)

    def test_conservation_and_signed_change(self):
        grams = study.read('project/system-inputs.json')['line']['gramsPerMetre']
        self.assertEqual(grams,82)
        self.assertEqual((self.report['inventoryM'],self.report['kgPerM']),(10,.082))
        self.assertAlmostEqual(self.report['lineKg'],.82)
        for r in self.report['rows']:
            stored = r['storedKg']
            self.assertEqual(set(stored),{'minimum','at22','maximum'})
            self.assertTrue(0<stored['minimum']<stored['at22']<stored['maximum'])
            low,high = r['paidRangeM']
            # Maximum deployed length leaves the least material in storage.
            for key,paid in [('minimum',high),('at22',r['paid22M']),('maximum',low)]:
                self.assertAlmostEqual(1000*stored[key]+2*grams*paid,820,places=9)
                self.assertAlmostEqual(r['storedEachM'][key]+paid,5,places=12)
                self.assertAlmostEqual(r['fractionStored'][key],stored[key]/.82,places=12)
            decrease,increase = r['deltaKg']
            self.assertTrue(decrease<0<increase)
            self.assertAlmostEqual(decrease+stored['at22'],stored['minimum'],places=12)
            self.assertAlmostEqual(increase+stored['at22'],stored['maximum'],places=12)
            self.assertAlmostEqual(r['peakAboveFrozenPercent'],100*(stored['maximum']/stored['at22']-1))

    def test_normalized_sensitivity(self):
        cases = study.read('project/posture-path.json')['cases']
        for r in self.report['rows']:
            model, = [v['model'] for v in cases if (v['profile'],v['kg'])==(r['shape'],r['kg'])]
            for dm,shift,moment in zip(r['deltaKg'],r['lowerShiftMmPer100Mm'],
                                       r['uprightMomentNmPer100Mm'],strict=True):
                self.assertAlmostEqual(shift*r['lowerKg'],100*dm,places=12)
                self.assertAlmostEqual(1000*moment,shift*r['lowerKg']*model['gravity'],places=10)
        for key in ('actualPacking','regionCapacity','loadedTrajectory','timeVaryingTransfer','physicalFit'):
            self.assertIsNone(self.report[key])

    def test_catalogue_ratios_are_per_side(self):
        examples = study.read('project/nine-packspace-inputs.json')['examples']
        rates = {v['name']:(v['litres'],v['metres']) for v in examples if v['name'].startswith('Petzl BUCKET')}
        self.assertEqual(rates,{'Petzl BUCKET 15':(15,45),'Petzl BUCKET 30':(30,115)})
        for r in self.report['rows']:
            self.assertCountEqual([v['basis'] for v in r['labels']],rates.keys())
            for label in r['labels']:
                litres,metres = rates[label['basis']]
                volumes = label['perSideMl']
                self.assertEqual(set(volumes),set(r['storedKg']))
                self.assertAlmostEqual(label['additionalPeakMl'],volumes['maximum']-volumes['at22'])
                self.assertAlmostEqual(label['mlPerM']*metres,1000*litres)
                for stage,ml in volumes.items():
                    # Invert the catalogue conversion and join both sides.
                    recovered_metres = 2*ml/1000*metres/litres
                    self.assertAlmostEqual(recovered_metres*.082,r['storedKg'][stage],places=12)


if __name__=='__main__':
    unittest.main()
