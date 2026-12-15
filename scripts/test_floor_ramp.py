"""Check matched interruptions, preserving failed and incomplete runs."""
import unittest

import numpy as np

from scripts import floor_ramp as ramp


class Ramp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ramp.read(ramp.OUTPUT)
        cls.a,cls.b = cls.data['original'],cls.data['faster']

    def test_control(self):
        d,a,b = self.data,self.a,self.b
        old = ramp.read(ramp.cases.line.OUTPUT)
        self.assertEqual(d['sources'],ramp.sources())
        self.assertEqual(d['stateHash'],old['stateHash'])
        self.assertEqual(d['eventS'],old['eventS'])
        self.assertEqual(d['plan'],old['plan'])
        self.assertEqual(d['bodyLimitJ'],old['bodyLimitJ'])
        self.assertEqual(a['traceHash'],old['original']['traceHash'])
        self.assertNotEqual(a['traceHash'],b['traceHash'])
        self.assertEqual(a['rampS'],2*b['rampS'])
        self.assertEqual(a['rampS'],d['plan']['ramp'])
        self.assertEqual(a['common'][:2],b['common'][:2])
        self.assertEqual(a['common'][1]['afterS'],d['firstChangeS'])
        self.assertEqual(d['firstChangeS'],d['plan']['period'])
        self.assertIsNone(d['gridAgreement'])
        self.assertIsNone(d['hardwareVerified'])

    def test_timing(self):
        a,b = self.a,self.b
        for r in (a,b):
            c = ramp.capacity(r['samples']-1,r['rampS'])
            self.assertAlmostEqual(max(c),r['maxCapacityNm'])
            full = np.flatnonzero(c==ramp.PLAN['capNm'])
            self.assertEqual(r['firstCapS'],int(full[0])*ramp.DT if len(full) else None)
            self.assertEqual(r['end']['afterS'],(r['samples']-1)*ramp.DT)
            self.assertEqual(r['passed'],all(r['checks'].values()))
            self.assertEqual(r['checks']['body'],r['peakBodyErrorJ']<self.data['bodyLimitJ'])
            self.assertEqual(r['checks']['drive'],r['peakDriveErrorJ']<1e-7)
            self.assertEqual(r['checks']['duration'],r['end']['afterS']==3.)
        self.assertIsNone(a['firstCapS'])
        self.assertAlmostEqual(b['firstCapS'],.115)
        self.assertAlmostEqual(b['stationaryFromS'],.1845)

    def test_shared_window(self):
        a,b = self.a,self.b
        self.assertEqual(self.data['commonS'],a['end']['afterS'])
        self.assertEqual(a['common'][-1],a['end'])
        for x,y in zip(a['common'],b['common'],strict=True):
            self.assertEqual(x['afterS'],y['afterS'])
            self.assertLessEqual(x['afterS'],self.data['commonS'])
        self.assertAlmostEqual(a['firstContactS'],a['common'][-2]['afterS'])
        self.assertGreater(a['common'][-2]['payoutMps'],b['common'][-2]['payoutMps'])
        self.assertEqual(a['maxPullN'],a['commonPeakN'])
        self.assertGreater(b['commonPeakN'],a['commonPeakN'])
        self.assertGreater(b['maxPullN'],b['commonPeakN'])
        self.assertAlmostEqual(b['commonPeakN'],881.17,places=2)
        self.assertAlmostEqual(b['common'][-1]['gapMm'],2.10,places=2)

    def test_limits(self):
        a,b = self.a,self.b
        self.assertFalse(a['passed'])
        self.assertFalse(a['checks']['body'])
        self.assertEqual(a['stop'],'traction or line force')
        self.assertEqual(a['minPullN'],0)
        self.assertAlmostEqual(a['contactWindowS'],.01125)
        self.assertTrue(b['passed'])
        self.assertIsNone(b['stop'])
        self.assertIsNone(b['firstContactS'])
        self.assertIsNone(b['contactWindowS'])
        self.assertAlmostEqual(b['closest']['gapMm'],1.25,places=2)
        self.assertGreater(b['closest']['afterS'],b['stationaryFromS'])
        self.assertGreater(b['minPullN'],0)
        self.assertGreater(b['minWallN'],0)
        self.assertLess(b['peakBodyErrorJ'],.003)
        ref = ramp.read(ramp.cases.line.cases.active.OUTPUT)
        run, = [r for r in ref['runs'] if (r['kg'],r['dt'])==(120,.00025)]
        self.assertAlmostEqual(run['trace'][210]['gapMm'],5.13,places=2)
        self.assertGreater(run['trace'][209]['gapMm'],run['trace'][210]['gapMm'])
