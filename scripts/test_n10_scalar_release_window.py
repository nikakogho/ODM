import copy
import json
import unittest
from pathlib import Path
from scripts import n10_scalar_release_window as current, n10_service_pressure_window as old
from work import n10_wall_service_review as review

OLD = Path('work/n10-bank-service-normal-v1/summary.json')
PREFIX = Path('work/n10-armed-service-normal-v1/summary.json')


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.real = json.loads(OLD.read_bytes())
        cls.prefix = json.loads(PREFIX.read_bytes())

    def test_real_observations_use_shared_scalar_contract(self):
        self.assertIsInstance(self.real['samples'][0]['capacity_Nm'], float)
        self.assertEqual(old.assess(self.real),current.assess(self.real))
        result = current.assess(self.real)
        self.assertTrue(result['passed'])
        self.assertEqual(result['observed_samples'], 241)

    def changed(self):
        d = copy.deepcopy(self.real)
        p = current.Schedule(**d['profile'])
        r = next(r for r in d['samples'] if p.motion_start+.1 < r['time_s'] < p.motor_stop)
        return d, r

    def test_each_interior_failure_is_observed(self):
        for fault, gate in [('pressure','release_pressure'),('clearance','pad_clearance'),
                            ('capacity','zero_capacity'),('mode','open_mode'),('overpressure','maximum_pressure')]:
            d, r = self.changed()
            if fault == 'pressure': r['bank']['calipers'][0]['chamber_pressure_Pa'] = 101325.
            if fault == 'clearance': r['bank']['calipers'][0]['piston_position_m'] = 0.
            if fault == 'capacity': r['capacity_Nm'] = 1e-9
            if fault == 'mode': r['modes'][1] = 0
            if fault == 'overpressure': r['bank']['manifold_pressure_Pa'] = 1e6
            with self.subTest(fault=fault):
                result = current.assess(d)
                self.assertFalse(result['passed']); self.assertFalse(result['checks'][gate])

    def test_invalid_capacity_and_incomplete_clocks(self):
        for capacity in (True, [120.,0.], None, float('nan'), float('inf'), -.01):
            d, r = self.changed(); r['capacity_Nm'] = capacity
            with self.subTest(capacity=capacity), self.assertRaises(ValueError): current.assess(d)
        d, r = self.changed(); d['samples'].remove(r)
        self.assertFalse(current.assess(d)['passed'])

    def test_failed_prefix_stays_failed_and_thermal_formula_matches(self):
        before = json.dumps(self.prefix, sort_keys=True)
        result = review.assess(self.prefix)
        self.assertFalse(result['passed'])
        self.assertFalse(result['sampled_release_window']['exercised'])
        self.assertEqual(result['maximum_sampled_gas_K'], self.prefix['maximum_sampled_gas_K'])
        self.assertEqual(result['minimum_sampled_gas_K'], self.prefix['minimum_sampled_gas_K'])
        self.assertEqual(result['maximum_sampled_wall_K'], self.prefix['maximum_sampled_wall_K'])
        self.assertEqual(json.dumps(self.prefix, sort_keys=True), before)

    def test_bad_gas_store_rejected(self):
        d = copy.deepcopy(self.prefix); d['samples'][0]['bank_state'][0] = 0.
        with self.assertRaises(ValueError): review.assess(d)


if __name__ == '__main__': unittest.main()
