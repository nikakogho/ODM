"""Verify the refined virtual comparison without crediting an incomplete landing."""
import unittest

from scripts import floor_refine as study


class FloorRefine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.original = study.read(study.fine.prior.OUTPUT)

    def test_control_and_scope(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['plan'],dict(self.original['plan'],step=.000125))
        self.assertEqual(d['bodyLimitJ'],self.original['bodyLimitJ'])
        self.assertEqual(set(d['controls']),{'ascent.json','active.json'})
        self.assertLess(max(d['controlErrorJ'],d['ascentErrorJ']),.003)
        first,second = d['activeTouch']
        self.assertEqual(first['firstS'],second['firstS'])
        self.assertLess(abs(first['impulseNs']-second['impulseNs']),.00001)
        self.assertGreater(second['peakN'],first['peakN']*2)
        self.assertIsNone(d['hardwareVerified'])
        self.assertIsNone(d['gridAgreement'])
        self.assertEqual([r['eventS'] for r in d['rows']],[16,20])
        for r,base in zip(d['rows'],self.original['rows'],strict=True):
            self.assertEqual(r['matchedSamples'],r['eventS']*10+1)
            self.assertEqual(r['matchedSamples'],base['matchedSamples'])
            self.assertNotEqual(r['traceHash'],base['traceHash'])
            self.assertEqual(r['start']['s'],r['eventS'])
            self.assertEqual(r['start']['loadN'],0)
            self.assertGreater(r['start']['gapMm'],0)
            c = r['comparison']
            self.assertEqual(c['firstGridErrorJ'],base['bodyErrorJ'])
            self.assertAlmostEqual(c['errorRatio'],r['bodyErrorJ']/base['bodyErrorJ'])
            self.assertAlmostEqual(c['durationChangeS'],r['endS']-base['endS'])
            for k,v in c['maxApproachDifferences'].items():
                self.assertGreaterEqual(v,abs(r['start'][k]-base['start'][k]))

    def test_result(self):
        a,b = self.data['rows']
        for r in (a,b):
            self.assertFalse(r['checks']['body'])
            self.assertTrue(r['checks']['drive'])
            self.assertTrue(.48<r['comparison']['errorRatio']<.51)
        self.assertIsNone(a['first'])
        self.assertIsNone(a['stop'])
        self.assertTrue(a['audit']['peak']['otherJ']<0<a['audit']['peak']['lineJ'])
        self.assertEqual(b['stop'],b['comparison']['firstGridStop'])
        self.assertEqual(b['minPullN'],0)
        self.assertIsNone(b['firstCapS'])
        self.assertLess(b['maxCapacityNm'],13)
        self.assertAlmostEqual(b['first']['windowS'],.011125)
        self.assertAlmostEqual(b['comparison']['commonWindowS'],.011)
        self.assertAlmostEqual(b['comparison']['earlyImpulseNs'],29.97,places=2)
        self.assertAlmostEqual(b['comparison']['firstGridEarlyImpulseNs'],29.66,places=2)
        self.assertAlmostEqual(b['audit']['firstExcess']['afterS']-b['first']['afterS'],.0035)
        delta = b['audit']['afterContact']
        self.assertTrue(.86<delta['lineJ']/delta['totalJ']<.87)

    def test_accounting(self):
        for r in self.data['rows']:
            a = r['audit']
            self.assertEqual(r['checks']['body'],r['bodyErrorJ']<.003)
            self.assertEqual(r['passed'],all(r['checks'].values()))
            self.assertEqual(a['firstExcess'] is None,r['checks']['body'])
            self.assertAlmostEqual(abs(a['peak']['totalJ']),r['bodyErrorJ'],places=6)
            self.assertLess(a['maxBeforeJ'],.003)
            self.assertLess(r['driveErrorJ'],1e-7)
            for name in ('atEvent','peak','firstExcess','atContact','end','afterContact'):
                point = a[name]
                if point is not None:
                    self.assertAlmostEqual(point['lineJ']+point['otherJ'],point['totalJ'],places=9)
                    self.assertAlmostEqual(sum(point[k] for k in ('curvatureJ','stiffnessJ','rateJ','clampJ')),
                                           point['lineJ'],places=8)
            if a['atContact'] is not None:
                self.assertAlmostEqual(r['first']['afterS'],a['atContact']['afterS'])
                for k in study.fine.FIELDS:
                    self.assertAlmostEqual(a['end'][k]-a['atContact'][k],a['afterContact'][k])
                if r['first']['windowS']<.05:
                    self.assertIsNone(r['first']['fullImpulseNs'])
