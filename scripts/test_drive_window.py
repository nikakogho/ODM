"""Offline tests of a conditional fixed-ratio comparison."""
import math
import unittest

import numpy as np

from scripts import drive_window as study


class DriveWindowTests(unittest.TestCase):
    def test_noncoincident_peaks(self):
        cfg = dict(thresholdMps=.001,tailN=1,radiusM=.5)
        row = study.side_load(np.arange(6)*.01,np.array([.2,.5,.001,-.25,0.,0.]),
                              np.array([11.,6.,21.,7.,8.,6.]),cfg,.01)
        self.assertEqual(row['active'],2)
        self.assertEqual(row['torque']['nm'],5.)
        self.assertEqual(row['torque']['watts'],2.)
        self.assertEqual(row['power']['watts'],2.5)
        self.assertEqual(row['reverse']['watts'],-1.5)
        self.assertAlmostEqual(row['netM'],.00451)
        self.assertAlmostEqual(row['reverseJ'],.015)
        self.assertEqual(row['allPeakNm'],10.)

    def test_distinct_constraints(self):
        spec = dict(ratedRPM=120,powerW=250)
        def bounds(power,eta=1.,factor=1.,rating=15):
            return study.interval(24,60,power,dict(ratedNm=rating),spec,eta,factor)
        self.assertTrue(bounds(120,.8)['overlap'])
        self.assertFalse(bounds(120,.79)['overlap'])
        self.assertFalse(bounds(120,1.,.8)['overlap'])
        self.assertFalse(bounds(220,.85,rating=45)['overlap'])
        self.assertIsNone(bounds(120,rating=None))

    def test_report(self):
        d = study.READ(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['plan'],study.PLAN)
        rows = d['rows']
        self.assertEqual(len({(r['mode'],r['kg'],r['sign'],r['dt'],r['side']) for r in rows}),72)
        self.assertEqual(len({r['traceHash'] for r in rows}),36)
        self.assertEqual(sum(r['n'] for r in rows),2404580)
        self.assertEqual(sum(r['active'] for r in rows),1262050)
        for r in rows:
            self.assertGreater(r['reverseJ'],29.)
            self.assertGreater(r['reverseM'],.052)
            for key in ['torque','power','speed','reverse']:
                x = r[key]
                self.assertAlmostEqual(x['watts'],x['nm']*x['rpm']*math.pi/30,9)
            self.assertLessEqual(r['torque']['watts'],r['power']['watts'])
            self.assertLessEqual(r['speed']['watts'],r['power']['watts'])
        for a in rows:
            b, = [r for r in rows if r['dt']!=a['dt']
                  and all(a[k]==r[k] for k in ('mode','kg','sign','side'))]
            self.assertLess(abs(a['power']['watts']-b['power']['watts']),.002)
        spec = study.READ(study.gear.screen.INPUT)
        budget = study.READ(study.gear.OUTPUT)['allocation']
        for key,subset,peak in [('all',rows,101.69674),('light',[r for r in rows if r['mode']!='reference'],97.75913)]:
            full = d[key]
            self.assertEqual(study.compare(subset,spec,budget),full)
            self.assertAlmostEqual(full['peakW'],peak,5)
            self.assertLess(full['peakW'],full['peakNm']*full['peakRpm']*math.pi/30)
            for e in full['examples']:
                w = e['window']
                if e['seller']=='Robodo':
                    self.assertIsNone(w)
                    continue
                rating, = [u['ratedNm'] for u in spec['units'] if u['seller']==e['seller']]
                # Independent intersection of per-side bounds.
                available = e['fraction']
                low = max(r['torque']['nm']/rating/e['efficiency']/available for r in subset)
                high = min(spec['ratedRPM']*available/r['speed']['rpm'] for r in subset)
                self.assertAlmostEqual(low,w['minRatio'])
                self.assertAlmostEqual(high,w['maxRatio'])
                self.assertTrue(w['powerWithin'])
                self.assertEqual(w['overlap'],low<=high)
                if available==.75 and e['efficiency']==.85:
                    self.assertEqual(w['overlap'],e['seller']=='Xrobo')
