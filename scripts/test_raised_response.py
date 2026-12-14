"""Offline checks on the raised geometry experiment."""
from hashlib import sha256
from itertools import product
import unittest

from scripts import raised_response as study


DATA = study.read(study.ROOT/study.OUTPUT)
MODES = ('separate','shared')
PEOPLE = (60,120)
STEPS = (.0005,.00025)
ROWS = {(r['mode'],r['kg'],r['sign'],r['dt']):r for r in DATA['rows']}


class Raised(unittest.TestCase):
    def test_starts(self):
        self.assertEqual(DATA['plan'], study.trial.PLAN)
        for name, digest in DATA['sources'].items():
            self.assertEqual(sha256((study.ROOT/name).read_bytes()).hexdigest(), digest, name)
        self.assertEqual(set(ROWS), set(product(MODES,PEOPLE,(-1,0,1),STEPS)))
        self.assertEqual(len(DATA['rows']), 24)
        starts = {(s['kg'],s['dt']):s for s in DATA['starts']}
        self.assertEqual(set(starts), set(product(PEOPLE,STEPS)))
        for s in starts.values():
            self.assertTrue(s['ready'] and all(s['gates'].values()))
            self.assertEqual(s['startFault'], 'NONE')
            self.assertLess(s['wrenchError'], 1e-7)
        for s in DATA['shifts']:
            self.assertLess(s['contactShiftMm'], .36)
            self.assertLess(abs(s['spanChangeMm']), 1e-9)
            self.assertAlmostEqual(s['originalBelowMm']-s['raisedBelowMm'], 100, places=5)
            for x,y,z in s['eyeChangeMm']:
                self.assertTrue(100 < y < 100.02 and 11 < abs(x) < 12 and 12 < z < 14)
        for (mode,kg,sign,dt),r in ROWS.items():
            for name in ('initialHash', 'inputHash', 'startHash'):
                self.assertEqual(r[name], starts[kg,dt][name])
            self.assertEqual(r['prefix'], ROWS[mode,kg,0,dt]['prefix'])
            self.assertEqual(r['prefix']['count'], 76)
            self.assertEqual(r['maxSentGapA']==0, mode=='shared')
            self.assertAlmostEqual(r['appliedImpulseNms'], sign*kg*9.80665*.025*.5)

    def test_outcomes(self):
        earlier = {(r['mode'],r['kg'],r['sign'],r['dt']):r for r in
                   study.read(study.ROOT/study.pulse.OUTPUT)['rows']}
        for key,r in ROWS.items():
            self.assertTrue(r['energyPass'])
            self.assertEqual(r['losses'], 0)
            self.assertGreater(r['minimumShare'], .33)
            self.assertEqual(r['passed'], r['sign']==0)
            if not r['sign']:
                self.assertTrue(all(r['checks'].values()) and all(r['missionChecks'].values()))
                self.assertLess(abs(r['finalRiseM']-.5), .01)
                continue
            self.assertEqual(r['fault'],'BODY_TILT_LIMIT')
            self.assertFalse(r['executed'])
            self.assertIsNone(r['finalRiseM'])
            self.assertEqual(r['matched']['throughS'], earlier[key]['tripS'])
            self.assertLess(r['matched']['raisedRad'], .15)
            self.assertGreater(r['tripS'], earlier[key]['tripS'])
            self.assertGreater(r['coast']['minNms'], 0)
            self.assertLess(r['coast']['throughS'], r['tripS'])
            self.assertLess(r['coast']['maxDiscrepancyNms'], .16)

    def test_resolution_and_plots(self):
        self.assertEqual(len(DATA['pairs']),12)
        for r in DATA['pairs']:
            self.assertEqual(r['passed'], r['sign']==0)
            if not r['sign']:
                continue
            x,y = [ROWS[r['mode'],r['kg'],r['sign'],dt] for dt in STEPS]
            self.assertAlmostEqual(x['tripS']-y['tripS'], .005 if r['kg']==60 else 0)
            self.assertLess(r['throughCommon']['tiltDifferenceRad'], .000075)
            self.assertLess(r['throughCommon']['lineDifferenceN'], .02)
        self.assertEqual(len(DATA['plots']),4)
        for p in DATA['plots']:
            r = ROWS[p['mode'],p['kg'],1,.00025]
            self.assertAlmostEqual(dict(p['values'])[2.5], r['releaseRad'])
            self.assertAlmostEqual(p['values'][-1][0], r['tripS'])
            self.assertAlmostEqual(p['values'][-1][1], r['finalRad'])
