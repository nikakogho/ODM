"""Controls for the fixed-step comparison and checks on the saved runs."""
from copy import deepcopy
import json
import unittest

from scripts.contact_convergence import BASE, PLAN, STEPS, compare, screen
from scripts import report_contact_first as october


def receipt(folder):
    name = 'contact-first-original-120kg-dual_drive_power_loss.json'
    return json.loads((BASE.parent / folder / name).read_bytes())


class ComparisonControls(unittest.TestCase):
    def setUp(self):
        # Synthetic pair based on the archived fine receipt, with controlled event times.
        self.a = receipt('contact-first-power-refined-v1')
        self.a['summary']['timing'] = dict(injected_s=2.5, phase_s={'FAULT_STOP': 2.5})
        self.b = deepcopy(self.a)
        self.b['dt_s'] /= 2

    def test_exact_limits_and_overruns(self):
        self.a['summary'].update(achieved_rise_m=0., maximum_tension_n=1000.)
        self.b['summary'].update(achieved_rise_m=.002, maximum_tension_n=1002.)
        self.assertTrue(compare(self.a, self.b)['passed'])
        for key in ('achieved_rise_m', 'maximum_tension_n'):
            b = deepcopy(self.b)
            b['summary'][key] += 1e-8
            self.assertFalse(compare(self.a, b)['passed'])

    def test_misaligned_injection_or_detection_fails(self):
        for key in ('injected_s', 'FAULT_STOP'):
            b = deepcopy(self.b)
            timing = b['summary']['timing']
            (timing if key == 'injected_s' else timing['phase_s'])[key] += b['dt_s']
            self.assertFalse(compare(self.a, b)['passed'])

    def test_failure_controls(self):
        self.assertFalse(compare(self.a, None)['passed'])
        self.assertFalse(compare(self.a, self.a)['passed'])
        for updates in (dict(execution_completed=False), dict(passed_numerical_gates=False),
                        dict(inputs={}), dict(fault_time_s=2.4),
                        dict(fault_requested='remote_heartbeat_loss')):
            self.assertFalse(compare(self.a, {**self.b, **updates})['passed'])
        self.b['summary']['terminal_state'] = 'TIMEOUT'
        self.assertFalse(compare(self.a, self.b)['passed'])

    def test_historical_failure_preserved(self):
        coarse = receipt('contact-first-power-loss-v1')
        self.assertFalse(screen.assess(coarse)['reduced_pad_case_passed'])
        self.assertGreater(coarse['energy']['maximum_interface_mismatch_j'], .02)
        self.assertGreater(abs(coarse['summary']['maximum_tension_n'] -
                               self.a['summary']['maximum_tension_n']), 2.)


@unittest.skipUnless((BASE / 'runs/summary.json').exists(), 'saved comparison unavailable')
class SavedReceipts(unittest.TestCase):
    def test_saved_agreement_label_matches_raw_results(self):
        folder = BASE / 'runs'
        report = json.loads((folder / 'summary.json').read_bytes())
        archived = receipt('contact-first-power-refined-v1')
        self.assertTrue(report['sources_unchanged'])
        rows = []
        for dt in STEPS:
            path = folder / f'{dt*1000:g}ms.json'
            row = json.loads(path.read_bytes()) if path.exists() else None
            rows.append(row)
            if not row or not row['execution_completed']:
                continue
            self.assertEqual(row['dt_s'], dt)
            self.assertEqual(row['inputs'], archived['inputs'])
            self.assertEqual(row['initialization'], archived['initialization'])
            summary = row['summary']
            if dt == archived['dt_s']:
                for key in ('frames', 'samples', 'energy'):
                    self.assertEqual(row[key], archived[key], key)
                self.assertEqual({k: v for k, v in summary.items() if k != 'timing'},
                                 archived['summary'])
            self.assertEqual(october.classify(row)['reduced_pad_pass'],
                             row['decision']['reduced_pad_case_passed'])
            energy = row['energy']
            limits = PLAN['limits']
            gates = {key: 0 <= energy[key] <= limits[key] for key in (
                'maximum_body_residual_j', 'maximum_rotor_residual_j',
                'maximum_interface_mismatch_j')}
            self.assertEqual(gates, row['numerical_gates'])
            self.assertEqual(all(gates.values()), row['passed_numerical_gates'])
            first_fault = next(s for s in row['samples'] if s['fault_code'] != 'NONE')
            self.assertEqual(first_fault['elapsed_i2_2c_s'], summary['timing']['injected_s'])
            self.assertEqual(summary['contact_audit']['evaluations'],
                             4 * round(summary['timing']['end_s'] / dt) + 1)
            peak = max(max(s['left_tension_n'], s['right_tension_n']) for s in row['samples'])
            self.assertGreaterEqual(summary['maximum_tension_n'], peak)
        pairs = [compare(a, b) for a, b in zip(rows, rows[1:])]
        for pair, a, b in zip(pairs, rows, rows[1:]):
            if pair['passed']:
                self.assertTrue(october.compare(a, b)['passed'])
        self.assertEqual(report['pairs'], pairs)
        self.assertEqual(report['two_pair_agreement'], all(p['passed'] for p in pairs))


if __name__ == '__main__':
    unittest.main()
