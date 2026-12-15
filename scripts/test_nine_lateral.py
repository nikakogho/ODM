"""Offline independent checks on the nominal lateral mass audit."""
import unittest

from scripts import nine_lateral as study


class Lateral(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_reproduce(self):
        self.assertEqual(study.report(),self.data)
        for key in ('actualCentre','lateralBalance','physicalFit','installedMass'):
            self.assertIsNone(self.data[key])

    def test_unbalanced_pair(self):
        boxes = self.data['boxes']
        for k in ('limiter','brake','drive','power'):
            group = [r for r in boxes if r['key']==k]
            self.assertEqual(len(group),1 if k=='power' else 2)
            self.assertEqual(sum(r['xMm']*r['kg'] for r in group),0.)
        self.assertAlmostEqual(self.data['lateralKgMm'],(1.2-.8)*164.5)
        kg = 4.96+2.84+8.56+3.2*.45359237+2
        self.assertAlmostEqual(self.data['boxedKg'],kg)
        self.assertAlmostEqual(self.data['boxedXmm'],65.8/kg)

    def test_inventory_and_failures(self):
        d = self.data
        self.assertEqual(d['inventory']['lineKg'],50*82/1000)
        self.assertIsNone(d['inventory']['storedLineCentre'])
        self.assertIsNone(d['inventory']['storedLineEnvelope'])
        self.assertAlmostEqual(d['gearKg'],30+8.56-7+3.2*.45359237-2.5)
        self.assertCountEqual([(r['shape'],r['kg']) for r in d['rows']],
                              [(s,m) for s in ('short','tall') for m in (60,120)])
        for r in d['rows']:
            self.assertAlmostEqual(r['lowerGearKg'],4.1+2.11+.8+r['frameKg'])
            self.assertAlmostEqual(r['upperGearKg']+r['lowerGearKg'],d['gearKg'])
            self.assertTrue(.197<r['unassignedUpperKg']<.204)
            self.assertEqual(r['modelXmm'],0.)
            self.assertAlmostEqual(r['ifRemainderCentredXmm'],65.8/(r['kg']+d['gearKg']))
            failure = r['shape']=='tall' and r['kg']==120
            self.assertEqual(r['stops'],['No unique final equilibrium' if failure else None]*2)


if __name__=='__main__':
    unittest.main()
