"""Preserve matched starting conditions and distinguish a completed run from a stop."""
import unittest
from scripts import small_stop as s


class Ceilings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = s.read(s.OUTPUT)

    def test_sources(self):
        self.assertEqual(self.d['sources'],s.sources())
        self.assertEqual((self.d['wearerKg'],self.d['equipmentKg'],self.d['dt']),(120,30,.00025))
        self.assertIsNone(self.d['hardwareVerified'])
        self.assertIsNone(self.d['lowerCeilingGridAgreement'])

    def test_matched(self):
        rows = self.d['rows']
        self.assertEqual([v['limitNm'] for v in rows],[32,20,16])
        old = s.read(s.prior.OUTPUT)['intervention']
        for k in ('postHash','checks','traceHash','dropMm','energy'):
            self.assertEqual(rows[0][k],old[k])
        for v in rows:
            for k in ('prefixHash','triggerS','startMm','startDownSpeed'):
                self.assertEqual(v[k],old[k])
            self.assertEqual(v['passed'],not v['failed'])
            self.assertEqual(v['failed'],[k for k,ok in v['checks'].items() if not ok])
            if v['completed']:
                self.assertGreater(v['brakeJ'],0)
            self.assertGreater(v['firstLimitAfterS'],0)

    def test_prefix_only(self):
        original,middle,small = self.d['rows']
        for row in (original,middle,small):
            self.assertEqual(len(row['dropSeriesMm']),25)
            self.assertAlmostEqual(row['dropSeriesMm'][-1],row['dropAt600Mm'],places=4)
            self.assertTrue(all(t>.60 for t in row['firstExcessS'].values()))
        self.assertEqual([v['passed'] for v in self.d['rows']],[True,False,False])
        self.assertAlmostEqual(middle['over150S'],.5535)
        self.assertTrue(middle['checks']['numerical'])
        self.assertLess(middle['finalVerticalSpeed'],0)
        self.assertAlmostEqual(small['over150S'],.495)
        self.assertFalse(small['completed'])
        self.assertIsNone(small['dropMm'])
        self.assertIsNone(small['brakeJ'])
        self.assertIsNone(small['finalVerticalSpeed'])
        self.assertIn('inventory exhausted',small['failure'])
        self.assertLess(small['verticalAt600'],0)
