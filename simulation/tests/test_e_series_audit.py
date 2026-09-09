import unittest
from simulation.scripts.audit_e_series import accept,compare,wave_screen,distributed_dynamic_stiffness

class AuditTests(unittest.TestCase):
    def test_empty_or_failed_execution_not_accepted(self):
        self.assertFalse(accept(dict(name='empty'))['accepted'])
    def test_false_numeric_gate_rejects(self):
        r=dict(name='x',execution_completed=True,numerical_gates={'failed':False})
        self.assertFalse(accept(r)['accepted'])
    def test_missing_refinement_case_not_passed(self):
        self.assertFalse(compare({}, {})['passed'])
    def test_wave_screen_static_limit_and_mesh(self):
        rows=wave_screen();self.assertEqual(len(rows),60)
        for r in rows:
            self.assertLess(r['mesh64_error'],r['mesh16_error']+1e-10)
            zero=distributed_dynamic_stiffness(r['length_m'],r['ea_n'],r['density_kg_m'],1e6,0,64)
            self.assertAlmostEqual(zero['continuum_stiffness_n_per_m'],r['static_stiffness_n_m'],places=8)
        self.assertTrue(any(r['detail_screen_triggered'] for r in rows))
        self.assertTrue(all(not r['detail_screen_triggered'] for r in rows if r['length_m']==3.4 and r['frequency_hz']<=10))
