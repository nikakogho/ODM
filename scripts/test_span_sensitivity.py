import json
import unittest

from scripts import span_sensitivity as study


class DemandStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((study.STUDY/'summary.json').read_bytes())
        cls.grid = {(c['kg'], c['equivalent_offset_m']): c for c in cls.data['cases']}

    def test_reproduce(self):
        self.assertEqual(study.report(),self.data)
        self.assertEqual(len(self.grid),21)

    def test_fixed_pair_error_is_the_external_couple(self):
        for (kg, dz), c in self.grid.items():
            frozen = c['frozen']
            self.assertAlmostEqual(frozen['pitch_error_Nm'],kg*9.80665*dz,delta=1e-7)
            self.assertAlmostEqual(frozen['normal_error_N'],0.,delta=1e-7)
            self.assertEqual(frozen['accepted'],dz == 0)
            self.assertTrue(frozen['compression'] and frozen['share_ok'])
            if dz == 0:
                self.assertTrue(c['refitted']['accepted'])

    def test_analytic_height_and_moment_bounds(self):
        cfg = study.start.scenario()
        for r in json.loads(study.start.REPLAY.read_bytes())['runs']:
            _, target, _ = study.start.initial(r,cfg)
            for dz in [-.025,0.,.025]:
                c = self.grid[r['person_kg'],dz]
                height = c['required_height_m']
                self.assertAlmostEqual(height*target.normal_n + target.moment_about_com_n_m[0],
                                       c['applied_pitch_Nm'])
                low,high = c['full_height_interval_m']
                upper_share = (height-low)/(high-low)
                self.assertEqual(c['within_pair'], 0 <= upper_share <= 1)
                self.assertEqual(c['within_share_bound'], .1 <= upper_share <= .9)
                self.assertEqual(c['within_height_gate'], abs(height) <= .48)

    def test_distinguish_reduced_share_from_unreachable(self):
        failed = {k for k,v in self.grid.items() if not v['refitted']['accepted']}
        self.assertEqual(failed,{(110,.025),(120,.025)})
        first,second = [self.grid[kg,.025] for kg in (110,120)]
        self.assertTrue(first['refitted']['compression'])
        self.assertFalse(first['refitted']['share_ok'])
        self.assertTrue(first['within_pair'])
        self.assertLess(first['refitted']['max_wrench_error_si'],1e-7)
        self.assertFalse(second['within_pair'] or second['within_height_gate'])
        self.assertIn('reason',second['refitted'])
