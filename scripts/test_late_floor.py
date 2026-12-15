"""Regression for the moving, unoccupied near-floor interruption pair."""
import unittest

from scripts import late_floor as study


class LateFloor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.a,cls.b = cls.data['original'],cls.data['faster']

    def test_approach(self):
        d = self.data
        old = study.read(study.ramp.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['eventS'],21)
        self.assertEqual(d['plan'],dict(old['plan'],events=[21]))
        self.assertEqual(d['bodyLimitJ'],old['bodyLimitJ'])
        self.assertEqual(d['ascentSamples'],481)
        self.assertEqual(d['matchedSamples'],211)
        self.assertLess(d['restartDifferenceJ'],1e-8)
        self.assertIsNone(d['gridAgreement'])
        self.assertIsNone(d['hardwareVerified'])
        self.assertEqual(self.a['start'],self.b['start'])
        self.assertAlmostEqual(self.a['start']['gapMm'],5.13,places=2)
        self.assertAlmostEqual(d['approachMmPerS'],-18.66,places=2)
        self.assertAlmostEqual(d['active']['firstContactS'],.39625)
        self.assertGreater(d['active']['next']['gapMm'],3.)
        self.assertGreater(d['active']['next']['s']-21,self.b['end']['afterS'])
        for name in ('original','faster'):
            r = d[name]
            self.assertEqual(r['rampS'],old[name]['rampS'])
            self.assertEqual(r['earlier'],{k:old[name][k] for k in r['earlier']})
            self.assertGreater(r['earlier']['start']['gapMm'],10.)
        self.assertTrue(self.b['earlier']['passed'])
        self.assertIsNone(self.b['earlier']['firstContactS'])

    def test_shared_interval(self):
        a,b = self.a,self.b
        self.assertEqual(a['shared'][:2],b['shared'][:2])
        self.assertEqual(a['shared'][1]['afterS'],.005)
        self.assertEqual(a['samples'],355)
        self.assertEqual(b['samples'],393)
        self.assertEqual(self.data['commonS'],a['end']['afterS'])
        for x,y in zip(a['shared'],b['shared'],strict=True):
            self.assertEqual(x['afterS'],y['afterS'])
            self.assertLessEqual(x['afterS'],self.data['commonS'])
        self.assertEqual(a['shared'][-1]['pullN'],0.)
        self.assertEqual(round(b['shared'][-1]['pullN']),289)
        self.assertAlmostEqual(b['end']['afterS']-a['end']['afterS'],.0095)

    def test_both_stopped(self):
        for r,contact,bad,end in ((self.a,.07375,.07775,.0885),(self.b,.076,.08225,.098)):
            self.assertEqual(r['stop'],'traction or line force')
            self.assertFalse(r['passed'])
            self.assertEqual({k for k,v in r['checks'].items() if not v},{'duration','body'})
            self.assertIsNone(r['firstCapS'])
            self.assertLess(r['maxCapacityNm'],self.data['plan']['capNm'])
            self.assertAlmostEqual(r['firstContactS'],contact)
            self.assertAlmostEqual(r['firstExcess']['afterS'],bad)
            self.assertAlmostEqual(r['end']['afterS'],end)
            self.assertAlmostEqual(r['contactWindowS'],end-contact)
            self.assertLess(r['contactWindowS'],.05)
            self.assertFalse(r['fullWindow'])
            self.assertLess(abs(r['atContact']['errorJ']),self.data['bodyLimitJ'])
            self.assertGreater(abs(r['firstExcess']['errorJ']),self.data['bodyLimitJ'])
            self.assertGreater(r['firstExcess']['pullN'],500.)
            self.assertGreater(r['lastFiveMsImpulseNs'],0.)
            self.assertGreater(r['lastStepFloorN'],0.)
            self.assertLess(r['shaftTravelAfterContactRad'],0.)
            self.assertLess(r['changeInExtensionMm'],0.)
            z = r['endTerms']
            self.assertEqual(z['pullN'],0.)
            self.assertLess(z['pullN'],r['tractionFloorN'])
            self.assertGreater(z['extensionMm'],0.)
            self.assertGreater(z['payoutMps'],z['radialMps'])
            self.assertLess(z['elasticN']+z['dampingN'],0.)
