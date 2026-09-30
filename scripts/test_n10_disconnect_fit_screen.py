import copy
import json
from pathlib import Path
import unittest
from scripts import n10_disconnect_fit_screen as a


class Tests(unittest.TestCase):
    def args(self):
        return [json.loads(Path(p).read_bytes()) for p in ('simulation/configs/n10-ogura-disconnect-comparator.json','work/n09-swivel-owned-package-v3/input.json','work/n09-swivel-owned-package-v3/summary.json')]
    def test_actual_gap_mass_and_power_consequences(self):
        r=a.assess(*self.args())
        self.assertAlmostEqual(r['bare_package_gap_m'],.057)
        self.assertAlmostEqual(r['catalogue_P_L_Q_span_m'],.087)
        self.assertAlmostEqual(r['minimum_added_axial_room_m'],.03)
        self.assertFalse(r['bare_axial_drop_in']);self.assertFalse(r['selected'])
        self.assertEqual(r['total_coil_W'],70.)
        self.assertAlmostEqual(r['equipment_mass_retaining_old_support_allowance_kg']-r['equipment_mass_lower_bound_kg'],1.5)
    def test_rotor_energy_uses_outer_barrel_and_rope_center(self):
        config,package,owned=self.args();r=a.assess(config,package,owned)
        self.assertAlmostEqual(r['radius_m'],.0455)
        self.assertAlmostEqual(r['armature_only_incremental_launch_energy_J'],.5*(.00153-.00075)*(13/.0455)**2)
        self.assertTrue(r['allowable_speed_pass'])
    def test_more_gap_does_not_prove_complete_package(self):
        config,package,owned=self.args()
        next(r for r in package['package']['components'] if r['name']=='left_limiter')['center_m'][1]+=.04
        r=a.assess(config,package,owned);self.assertTrue(r['bare_axial_drop_in']);self.assertFalse(r['hardware_ready'])
        next(r for r in package['package']['components'] if r['name']=='left_limiter')['center_m'][0]+=.01
        with self.assertRaises(ValueError):a.assess(config,package,owned)


if __name__=='__main__':unittest.main()
