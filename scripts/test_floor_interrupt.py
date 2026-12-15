"""Preserve the failed interrupted cases without scoring an incomplete landing."""
import unittest

from scripts import floor_interrupt as study


class FloorInterruption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = study.read(study.OUTPUT)
        cls.early,cls.late = cls.report['rows']
        cls.control, = [r for r in study.read(study.cases.active.OUTPUT)['runs']
                         if (r['kg'],r['dt'])==(120,.00025)]

    def test_approach(self):
        d = self.report
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['plan'],study.PLAN)
        self.assertEqual(d['bodyLimitJ'],.003)
        self.assertIsNone(d['gridAgreement'])
        self.assertIsNone(d['hardwareVerified'])
        for event,r in zip((16,20),d['rows'],strict=True):
            self.assertEqual(r['eventS'],event)
            self.assertEqual(r['matchedSamples'],10*event+1)
            self.assertEqual(r['start'],self.control['trace'][event*10])
            self.assertAlmostEqual(r['history'][0]['gapMm'],r['start']['gapMm'],places=4)
            self.assertAlmostEqual(r['history'][-1]['afterS'],r['endS']-event)
            self.assertEqual(r['start']['loadN'],0)
            self.assertGreater(r['minWallN'],0)
            self.assertAlmostEqual(r['activeFirstS'],self.control['firstTouch']['s']-event)

    def test_failure(self):
        for r in self.report['rows']:
            self.assertFalse(r['passed'])
            self.assertFalse(r['checks']['body'])
            self.assertTrue(r['checks']['drive'] and r['checks']['depth'] and r['checks']['acceleration'])
            self.assertGreater(r['bodyErrorJ'],.003)
            self.assertLess(r['driveErrorJ'],1e-7)
            self.assertLess(r['excessWorkJ'],1e-8)
            self.assertTrue(0<r['brakeJ']<r['driveLossIncludingBrakeJ'])
            a = r['audit']
            self.assertEqual(r['traceHash'],a['traceHash'])
            self.assertLess(a['maxBeforeJ'],.003)
            self.assertGreaterEqual(abs(a['firstExcess']['errorJ']),.003)
            self.assertAlmostEqual(abs(a['peak']['errorJ']),r['bodyErrorJ'],places=6)
            self.assertGreater(a['firstExcess']['afterS'],0)
        self.assertAlmostEqual(self.early['audit']['firstExcess']['afterS'],.23425)
        self.assertIsNone(self.early['audit']['atContact'])
        b = self.late['audit']
        self.assertLess(abs(b['atContact']['errorJ']),.003)
        self.assertAlmostEqual(b['firstExcess']['afterS']-b['atContact']['afterS'],.00175)
        self.assertLess(abs(b['end']['offsetJ']-b['atContact']['offsetJ']),.00015)
        self.assertGreater(b['end']['errorJ']-b['atContact']['errorJ'],.022)
        self.assertAlmostEqual(self.early['bodyErrorJ'],.007346,places=6)
        self.assertAlmostEqual(self.late['bodyErrorJ'],.019331,places=6)

    def test_contact_and_ceiling(self):
        a,b = self.early,self.late
        self.assertTrue(a['checks']['complete'])
        self.assertEqual(a['maxCapacityNm'],32)
        self.assertAlmostEqual(a['firstCapS'],.23)
        self.assertIsNone(a['first'])
        self.assertEqual(a['peakFloorN'],0)
        self.assertFalse(b['checks']['complete'])
        self.assertEqual(b['stop'],'traction or line force')
        self.assertEqual(b['minPullN'],0)
        self.assertAlmostEqual(b['endS'],20.138)
        self.assertIsNone(b['firstCapS'])
        self.assertLess(b['maxCapacityNm'],13)
        self.assertAlmostEqual(b['first']['afterS'],.12675)
        self.assertAlmostEqual(b['first']['afterS'],b['audit']['atContact']['afterS'])
        self.assertAlmostEqual(b['first']['windowS'],.01125)
        self.assertIsNone(b['first']['fullImpulseNs'])
        self.assertGreater(b['activeFirstS'],1)
