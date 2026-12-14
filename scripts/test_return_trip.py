"""Offline checks of the saved round trip and its interpretation."""
import unittest

import numpy as np

from scripts import return_trip as r


class Trip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = r.READ(r.OUTPUT)

    def test_reference(self):
        t = np.linspace(0,5,1001)
        y = np.array([r.cases.remaining(v,5) for v in t])
        self.assertTrue(np.all(np.diff(y)<0))
        np.testing.assert_allclose(y+y[::-1],1.)
        self.assertEqual(r.cases.remaining(-1,5),1)
        self.assertEqual(r.cases.remaining(6,5),0)
        self.assertAlmostEqual(max(-np.diff(y)/.005),1.5/5,places=5)

    def test_hold(self):
        track = [[i*.005,'BRAKE_HOLD',0,.005,(i+1)*.005,.001,1.,.8] for i in range(200)]
        self.assertTrue(r.held(track,.995,0))
        self.assertFalse(r.held(track,.99,0))
        for field,value in [(1,'TARGET_SETTLE'),(3,.011),(4,0.),(5,-.016),(6,.99)]:
            bad = [v.copy() for v in track]
            bad[120][field] = value
            self.assertFalse(r.held(bad,.995,0))

    def test_grid(self):
        self.assertEqual(self.d['sources'],r.sources())
        self.assertEqual(self.d['plan'],r.cases.PLAN)
        old = {(v['kg'],v['dt']):v for v in r.READ(r.prior.OUTPUT)['rows'] if v['sign']==0}
        self.assertEqual(len(self.d['rows']),4)
        self.assertEqual(set(old),{(v['kg'],v['dt']) for v in self.d['rows']})
        for row in self.d['rows']:
            ref = old[row['kg'],row['dt']]
            self.assertEqual(row['sign'],0)
            self.assertEqual(row['inputHash'],ref['inputHash'])
            self.assertEqual(row['ascentHash'],ref['framesHash'])
            self.assertEqual(row['topS'],ref['endS'])
            self.assertEqual(row['n'],round(row['endS']/.005)+1)
            self.assertGreater(row['minPointN'],0)
            self.assertTrue(row['passed'] and all(row['checks'].values()))
            self.assertFalse(row['legacyAscentPass'])
            self.assertLess(row['endS']-row['topS'],14)
            self.assertLess(abs(row['returnErrorMm']),10)
            self.assertGreater(row['peakLagMm'],120)
            self.assertEqual(row['peakDownS'],15.68 if row['kg']==60 else 14.735)
            self.assertTrue(240<row['peakDownRiseMm']<247)
            self.assertTrue(.135<row['peakDownSpeed']<.14)
            self.assertLess(row['minRiseMm'],row['returnErrorMm'])
            tension = row['tension']
            self.assertEqual(tension['oldLimitN'],600)
            for value in (tension['startN'],tension['minimumN']):
                self.assertEqual(value>=600,tension['meetsOldLimit'])
            self.assertEqual(tension['meetsOldLimit'],row['kg']==120)
            plot = row['plot']
            self.assertTrue(np.all(np.diff([x[0] for x in plot])>0))
            self.assertEqual(plot[0],[0,500,0])
            self.assertAlmostEqual(plot[-1][0],row['endS'])
            self.assertEqual(plot[-1][1],0)
            self.assertAlmostEqual(plot[-1][2],row['returnErrorMm'],places=3)
            self.assertTrue(any(t==row['returnS'] and v==500 for t,v,_ in plot))

    def test_pairs(self):
        self.assertEqual(len(self.d['pairs']),2)
        for p in self.d['pairs']:
            a,b = [x for x in self.d['rows'] if x['kg']==p['kg']]
            self.assertAlmostEqual(abs(a['returnErrorMm']-b['returnErrorMm']),1000*p['rise_difference_m'])
            self.assertLess(p['rise_difference_m'],.002)
            self.assertAlmostEqual(abs(a['peakTensionN']-b['peakTensionN']),p['peak_difference_n'])
            self.assertLess(p['peak_difference_n'],2)
            self.assertTrue(p['agreement'] and p['passed'])


if __name__=='__main__':
    unittest.main()
