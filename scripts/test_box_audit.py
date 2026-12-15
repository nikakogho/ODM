"""Slot reuse, volume, grouping and two independent mass cases."""
import json
import unittest

from scripts import box_audit as audit


class BoxAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads((audit.ROOT/audit.OUTPUT).read_bytes())

    def test_reproduce(self):
        self.assertEqual(audit.report(),self.result)
        self.assertEqual(self.result['oldCrossingProfiles'],12)
        self.assertEqual(self.result['oldLitres'],10.2418)
        self.assertEqual(self.result['boxCount'],9)

    def test_slot_limits(self):
        self.assertTrue(audit.fits([1,4,2],[2,1,4]))
        self.assertFalse(audit.fits([3,3,1],[5,2,2]))
        with self.assertRaises(ValueError):
            audit.fits([2,0,1],[2,1,1])
        boxes = self.result['boxes']
        self.assertEqual(boxes['drive']['oldFits'],['brake','power'])
        self.assertEqual(boxes['brake']['oldFits'],[])
        self.assertLess(boxes['brake']['oldByVolume'],boxes['brake']['quantity'])
        self.assertFalse(boxes['brake']['viewerFit'])
        self.assertEqual(boxes['power']['oldFits'],['power'])
        for b in boxes.values():
            for k,mm in self.result['oldSlots'].items():
                expected = all(a<=s for a,s in zip(sorted(b['mm']),sorted(mm)))
                self.assertEqual(expected,k in b['oldFits'])

    def test_volume_and_unknowns(self):
        d = self.result
        self.assertAlmostEqual(d['productLitres'],(2*120**2*56+2*150**2*54.9+2.8*3*6*25.4**3)/1e6)
        self.assertAlmostEqual(d['assumedLitres'],(2*80*110**2+2*60*100**2)/1e6)
        self.assertAlmostEqual(d['boxLitres'],8.04520803)
        self.assertLess(d['productLitres'],d['viewerLitres'])
        self.assertGreater(d['boxLitres'],d['viewerLitres'])
        self.assertLess(d['boxLitres'],d['oldLitres'])
        self.assertAlmostEqual(d['nominalLineLitres'],4.75165889)
        for k in ('lineStorageLitres','installedLitres','installedKg','fitVerified'):
            self.assertIsNone(d[k])
        self.assertIsNone(d['unboxedKg']['customHarness'])

    def test_mass(self):
        d = self.result
        for key,kg in [('catalogue',7),('listing',12)]:
            row = d['cases'][key]
            self.assertAlmostEqual(row['boxedAllowanceKg'],2.84+2.5+2+4.96+kg)
            self.assertAlmostEqual(row['beforeHarnessKg'],row['boxedAllowanceKg']+4.1+.8+2.65934)
            self.assertAlmostEqual(row['upperRoomKg'],22.99-row['boxedAllowanceKg']-2.65934)
            self.assertAlmostEqual(row['withReferenceRoomKg'],30-row['beforeHarnessKg']-1.725)

    def test_mass_sources_cannot_be_swapped(self):
        data = {k:json.loads((audit.ROOT/f'project/{k}.json').read_bytes()) for k in audit.INPUTS}
        data['stop-room-inputs']['examples'][0]['catalogueKg'] = 6
        with self.assertRaisesRegex(ValueError,'Brake mass does not match source'):
            audit.compare(data)

    def test_missing_data(self):
        data = {k:json.loads((audit.ROOT/f'project/{k}.json').read_bytes()) for k in audit.INPUTS}
        data['layout-split']['ledger']['cases'].pop(1)
        with self.assertRaisesRegex(ValueError,'Missing brake comparison'):
            audit.compare(data)
