"""Offline checks for the time ordering of the sideways simulation failures."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPORT = json.loads((ROOT/'project/roll-timing.json').read_bytes())
OLD = json.loads((ROOT/'project/roll-response.json').read_bytes())
INTERFACE = 'maximum_interface_mismatch_j'


def index(rows):
    return {(r['kg'], r['sign'], r['dt']): r for r in rows if r['sign']}


class TiltTiming(unittest.TestCase):
    def test_same_disturbed_runs(self):
        for source, digest in REPORT['sources'].items():
            self.assertEqual(sha256((ROOT/source).read_bytes()).hexdigest(), digest, source)
        original = index(OLD['rows'])
        rows = index(REPORT['rows'])
        self.assertEqual(len(REPORT['rows']), 8)
        self.assertEqual(set(rows), set(original))
        for key, r in rows.items():
            ref = original[key]
            self.assertEqual(r['framesHash'], ref['frames_hash'])
            self.assertEqual(r['sensorsHash'], ref['trajectory_hash'])
            self.assertEqual(r['sampledFaultS'], ref['firstFrameFault'])
            self.assertEqual(r['fullMismatchJ'], ref['mismatchJ'])
            self.assertEqual(r['fullPeakN'], ref['maximum_tension_n'])
            self.assertFalse(ref['numerical'])
            self.assertEqual(r['states'], round(14/r['dt'])+1)

    def test_controller_and_energy_order(self):
        limits = REPORT['limitsJ']
        self.assertEqual(limits, {INTERFACE: .02, 'maximum_rotor_residual_j': 1e-8,
                                  'maximum_body_residual_j': .001})
        for r in REPORT['rows']:
            self.assertAlmostEqual(r['faultS'], 2.885 if r['kg'] == 60 else 2.765)
            self.assertAlmostEqual(r['faultS']-r['previousS'], .005)
            self.assertAlmostEqual(r['sampledFaultS']-r['faultS'], .015)
            self.assertLess(r['priorTiltRad'], r['limitRad'])
            self.assertEqual(r['limitRad'], .2)
            self.assertGreater(r['tiltRad'], r['limitRad'])
            self.assertTrue(r['energyPass'])
            for k, v in limits.items():
                self.assertTrue(0 <= r['throughFaultJ'][k] <= v)
            self.assertLess(r['sampledFaultS'], r['firstMismatchS'])
            self.assertLessEqual(r['priorMismatchJ'], limits[INTERFACE])
            self.assertGreater(r['firstMismatchJ'], limits[INTERFACE])
            self.assertGreater(r['fullPeakS'], r['faultS'])
            self.assertGreater(r['fullPeakN'], r['throughFaultPeakN'])
            self.assertEqual(r['maxTargetGapN'], 0)
            self.assertEqual(r['oppositeSamples'], 16)
            self.assertGreater(r['maxSpeedGapMps'], .30)

    def test_paired_timelines(self):
        pairs = REPORT['pairs']
        self.assertEqual(len(pairs), 4)
        self.assertEqual({(r['kg'], r['sign']) for r in pairs}, set(product((60, 120), (-1, 1))))
        rows = index(REPORT['rows'])
        for r in pairs:
            a, b = [rows[r['kg'], r['sign'], dt] for dt in (.0005, .00025)]
            self.assertTrue(r['sameFault'])
            self.assertEqual(a['faultS'], b['faultS'])
            self.assertEqual(r['throughS'], a['faultS'])
            self.assertEqual(r['comparedStates'], round(r['throughS']/.0005)+1)
            self.assertAlmostEqual(r['peakDifferenceN'], abs(a['throughFaultPeakN']-b['throughFaultPeakN']))
            self.assertAlmostEqual(r['fullPeakDifferenceN'], abs(a['fullPeakN']-b['fullPeakN']))
            self.assertLess(r['peakDifferenceN'], 2)
            self.assertEqual(r['fullPeakDifferenceN'] > 2, r['kg'] == 120)
