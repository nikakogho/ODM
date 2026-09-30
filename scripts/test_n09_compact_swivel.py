import copy,json,unittest
from pathlib import Path
import numpy as np
from work import n09_compact_swivel_screen as p,n09_swivel_pivot_relocation as relocation


class CompactSwivel(unittest.TestCase):
    def test_static_ratio_counterexample_and_mass_accounting(self):
        small=p.load_screen(.06,.04);large=p.load_screen(.06,.06)
        self.assertFalse(small['all_load_points_pass']);self.assertTrue(large['all_load_points_pass'])
        self.assertAlmostEqual(large['subtotal_kg'],.236+large['shaft_kg']+large['uniform_housing_kg'])
        self.assertGreater(large['shaft_kg'],small['shaft_kg'])

    def test_bearing_seats_and_thrust_fit_axially(self):
        near=.06;spacing=.06;d=p.dimensions(near,spacing)
        self.assertGreater(near-p.RADIAL['width_m']/2,d['front_distance_m'])
        self.assertGreater(d['rear_distance_m'],near+spacing+p.RADIAL['width_m']/2+p.THRUST['width_m'])
        self.assertGreater(spacing,p.RADIAL['width_m'])
        self.assertLess(d['rope_bore_m'],d['shaft_outer_m'])
        self.assertGreater(d['housing_outer_m'],p.RADIAL['outer_m'])

    def test_original_pivot_conflict_is_not_hidden(self):
        c=json.loads(Path('work/n09-supported-wave-v2-free8/summary.json').read_text())['input']
        new=p.layout.candidate(c,.06,.05);checks=p.inspect(new,.06,.06,[0])
        self.assertIn('left_drum',checks['fixed_hits'])
        self.assertEqual(checks['guide_box_hit_angles'],[])

    def test_extended_layout_preserves_bought_items_and_input(self):
        c=json.loads(Path('work/n09-supported-wave-v2-free8/summary.json').read_text())['input'];before=copy.deepcopy(c)
        new=relocation.relocated(c,.12,.05)
        self.assertEqual(c,before)
        for name in ('left_motor','right_motor','battery'):
            original=[r for r in c['package']['components'] if r['name']==name]
            self.assertTrue(original,name)
            self.assertEqual(original,[r for r in new['package']['components'] if r['name']==name])
        box=p.pivot_box(new,.06,.06);np.testing.assert_allclose(box['rotation'].T@box['rotation'],np.eye(3),atol=1e-14)

    def test_invalid_candidates_rejected(self):
        for near,space in ((.001,.04),(.03,.01),(float('nan'),.04)):
            with self.assertRaises(ValueError):p.dimensions(near,space)
        with self.assertRaises(ValueError):relocation.relocated({},.3,.05)


if __name__=='__main__':unittest.main()
