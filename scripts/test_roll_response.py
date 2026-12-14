"""Offline regression checks on the published sideways perturbation study."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPORT = json.loads((ROOT/'project/roll-response.json').read_bytes())
ROWS = {(r['kg'], r['sign'], r['dt']): r for r in REPORT['rows']}
WEIGHTS = (60, 120)
STEPS = (.0005, .00025)


class RollResponse(unittest.TestCase):
    def test_scope_and_evidence(self):
        self.assertEqual(len(REPORT['sources']), 27)
        for name, digest in REPORT['sources'].items():
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(), digest, name)
        self.assertEqual(len(REPORT['rows']), 12)
        self.assertEqual(set(ROWS), set(product(WEIGHTS, (-1, 0, 1), STEPS)))
        for (kg, sign, dt), row in ROWS.items():
            self.assertEqual((row['lower'], row['equipment']), (.4, 40))
            self.assertEqual(row['masses']['total_mass_kg'], kg+40)
            self.assertTrue(all(row['audit'].values()))
            self.assertTrue(row['execution_completed'])
            self.assertEqual(row['prefix']['count'], 76)
            self.assertEqual(row['prefix'], ROWS[kg, 0, dt]['prefix'])
            exp = row['exposure']
            self.assertEqual(exp['expected'], exp['derivatives'])
            self.assertEqual(exp['expected'], exp['evaluations'])
            self.assertAlmostEqual(exp['amplitude_Nm'], sign*kg*9.80665*.025)
            self.assertAlmostEqual(exp['peak_Nm'], abs(exp['amplitude_Nm']))
            self.assertAlmostEqual(exp['impulse_Nms'], 12*exp['amplitude_Nm'])
            self.assertEqual(row['frameCount']-row['sensorCount'], int(bool(sign) or (kg, dt) == (60, .0005)))

    def test_quiet_replays_match_archive(self):
        prior = json.loads((ROOT/'project/approach-study.json').read_bytes())
        controls = {(r['kg'], r['dt']): r for r in prior['rows'] if r['scale'] == .9}
        self.assertEqual(set(controls), set(product(WEIGHTS, STEPS)))
        for (kg, dt), control in controls.items():
            r = ROWS[kg, 0, dt]
            for key in ('input_hash', 'initialization_hash', 'trajectory_hash', 'frames_hash'):
                self.assertEqual(r[key], control[key])
            self.assertTrue(r['checks']['mission'] and r['numerical'])
            self.assertLess(r['mismatchJ'], .02)
            self.assertLess(r['motion']['tensionGapN'], .001)
            self.assertIsNone(r['firstFrameFault'])

    def test_mirrored_faults_and_prefault_window(self):
        for kg, when, loss, gap, travel, moment in [(60, 2.90, 4.06, 57.72, 140.60, 19.97),
                                                  (120, 2.78, 3.98, 87.64, 141.71, 30.41)]:
            for sign, dt in product((-1, 1), STEPS):
                r = ROWS[kg, sign, dt]
                self.assertFalse(r['checks']['mission'] or r['numerical'])
                self.assertEqual(r['fault_code'], 'BODY_TILT_LIMIT')
                self.assertAlmostEqual(r['firstFrameFault'], when)
                self.assertAlmostEqual(r['first_sensor_fault_s'], when)
                self.assertAlmostEqual(r['first_sampled_loss_s'], loss)
                self.assertEqual(r['support']['minimum_share'], 0)
                m = r['motion']
                self.assertAlmostEqual(m['throughS'], when-.02)
                self.assertAlmostEqual(m['n']*.02, when)
                self.assertGreater(m['minimumSampleShare'], .36)
                self.assertAlmostEqual(m['signedPeakN'], sign*m['tensionGapN'])
                self.assertAlmostEqual(m['signedPeakN'], -ROWS[kg, -sign, dt]['motion']['signedPeakN'])
                if dt == .00025:
                    self.assertAlmostEqual(m['tensionGapN'], gap, places=2)
                    self.assertAlmostEqual(m['travelGapMm'], travel, places=2)
                    self.assertAlmostEqual(m['peakMissedNm'], moment, places=2)
                self.assertGreater(r['mismatchJ'], .02)
                self.assertEqual({k for k, ok in r['energyChecks'].items() if not ok},
                                 {'maximum_interface_mismatch_j'})

    def test_full_run_disagreement_preserved(self):
        self.assertEqual(len(REPORT['pairs']), 6)
        for p in REPORT['pairs']:
            self.assertEqual(p['agreement'], p['sign'] == 0)
            self.assertLess(p['rise_difference_m'], .00004)
            unstable_peak = p['kg'] == 120 and p['sign'] != 0
            self.assertEqual(p['peak_difference_n'] > 2, unstable_peak)
            self.assertEqual(p['checks']['peak'], not unstable_peak)
            if unstable_peak:
                self.assertAlmostEqual(p['peak_difference_n'], 25.235, places=3)
