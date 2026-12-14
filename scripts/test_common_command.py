"""Public outputs, controller invariants and signed line moments."""
from hashlib import sha256
from itertools import product
import json
import unittest

from scripts import common_command as study


DATA = json.loads((study.ROOT/study.OUTPUT).read_bytes())
OLD = json.loads((study.ROOT/study.cases.probe.BASE).read_bytes())
TIMES = json.loads((study.ROOT/study.cases.TIMING).read_bytes())
ROWS = {study.key(r): r for r in DATA['rows']}


class Common(unittest.TestCase):
    def test_command_and_inactive_branch(self):
        for pair in ((0, 0), (3, -5), (4, 12), (-1, -1)):
            self.assertEqual(study.cases.command(pair, False), pair)
            a, b = study.cases.command(pair, True)
            self.assertEqual(a, b)
            self.assertEqual(a+b, sum(pair))

    def test_signed_moment(self):
        def line(x, force):
            return dict(eye_m=[x, 0., 0.], anchor_m=[x, 1., 0.], tension_n=force)
        for sign in (1, -1):
            f = dict(com_m=[.2*sign, .1, 0], lines=dict(left=line(-1.*sign, 10), right=line(1.*sign, 2)))
            m = study.moments(f, sign)
            self.assertAlmostEqual(m['netNm'], -10.4)
            self.assertAlmostEqual(m['equalNm'], -2.4)
            self.assertAlmostEqual(m['differenceNm'], -8)
            self.assertAlmostEqual(m['belowMm'], 100)

    def test_sources_and_setup(self):
        self.assertEqual(DATA['plan'], study.cases.PLAN)
        for name, digest in DATA['sources'].items():
            self.assertEqual(sha256((study.ROOT/name).read_bytes()).hexdigest(), digest, name)
        self.assertEqual(len(DATA['rows']), 12)
        self.assertEqual(set(ROWS), set(product((60, 120), (0, -1, 1), (.0005, .00025))))
        for ref in OLD['rows']:
            r = ROWS[study.key(ref)]
            self.assertEqual(r['inputHash'], ref['input_hash'])
            self.assertEqual(r['initialHash'], ref['initialization_hash'])
            self.assertEqual(r['prefix']['count'], 76)
            self.assertEqual(r['prefix'], ROWS[r['kg'],0,r['dt']]['prefix'])
            m = r['comparison']
            self.assertEqual(m['maxSentGapA'], 0)
            self.assertGreater(m['activeUpdates'], 0)
            self.assertEqual(set(m['energyJ']), set(study.LIMITS))
            for k, v in m['energyJ'].items():
                self.assertTrue(0 <= v <= study.LIMITS[k])
            if r['firstBadEnergyS'] is not None:
                self.assertLess(m['throughS'], r['firstBadEnergyS'])

    def test_no_quiet_regression_or_hidden_failures(self):
        times = {study.key(r): r for r in TIMES['rows']}
        for key, r in ROWS.items():
            kg, sign, dt = key
            self.assertEqual(r['mission'], sign == 0)
            self.assertEqual(r['referenceMission'], sign == 0)
            if sign == 0:
                self.assertTrue(r['executionCompleted'])
                self.assertIsNone(r['firstFaultS'])
                self.assertIsNone(r['firstBadEnergyS'])
                self.assertAlmostEqual(r['achievedRiseM'], r['referenceRiseM'], places=7)
                continue
            self.assertEqual(r['fault'], 'BODY_TILT_LIMIT')
            self.assertAlmostEqual(r['firstFaultS'], 3.555 if kg == 60 else 3.225)
            self.assertGreater(r['firstBadEnergyS'], r['firstFaultS'])
            for k, limit in study.LIMITS.items():
                self.assertLess(r['faultEnergyJ'][k], limit)
            m = r['comparison']
            self.assertEqual(m['throughS'], times[key]['faultS'])
            self.assertEqual(m['independent']['tiltRad'], times[key]['tiltRad'])
            self.assertLess(m['tiltRad'], .084)
            self.assertGreater(m['maxRequestedGapA'], 7)
            self.assertGreater(m['maxGapN'], 40)
            self.assertGreater(m['maxSpeedGapMps'], .08)
            z = m['moments']
            self.assertAlmostEqual(z['lastS'], m['throughS']-.005)
            self.assertLess(z['shared']['estimatedImpulseNms'], z['independent']['estimatedImpulseNms'])
            self.assertEqual(r['executionCompleted'], kg == 120)
            if kg == 60:
                self.assertIn('traction envelope exceeded', r['failure'])
                self.assertIsNone(r['achievedRiseM'])
                self.assertGreater(r['failedTick']*dt, r['firstBadEnergyS'])

    def test_timestep_sensitivity(self):
        self.assertEqual(len(DATA['pairs']), 6)
        for p in DATA['pairs']:
            if p['sign']:
                self.assertLess(p['ownFault']['lineDifferenceN'], .106)
                self.assertLess(p['ownFault']['tiltDifferenceRad'], .000059)
                self.assertLess(p['common']['throughS'], p['ownFault']['throughS'])
