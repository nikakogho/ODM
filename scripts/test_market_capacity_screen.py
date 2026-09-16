import unittest,math
from dataclasses import replace
from scripts.market_capacity_screen import Inputs,assess


class CapacityTests(unittest.TestCase):
    def test_mass_and_force_independent_hand_calculation(self):
        p=Inputs();r=assess(p)
        self.assertAlmostEqual(r['carried_mass_kg'],32.76)
        self.assertAlmostEqual(r['line_force_N'],152.76*10.81)
        self.assertAlmostEqual(r['drum_torque_Nm'],152.76*10.81*.055)
        self.assertTrue(r['necessary_conditions_pass']);self.assertFalse(r['hardware_ready'])

    def test_geometry_loss_and_radius_scaling(self):
        p=Inputs();one=assess(p);two=assess(replace(p,supported_lines=2))
        self.assertAlmostEqual(one['line_force_N'],2*two['line_force_N'])
        angled=assess(replace(p,angle_from_vertical_deg=60))
        self.assertAlmostEqual(angled['line_force_N'],2*one['line_force_N'])
        bigger=assess(replace(p,drum_radius_m=.11))
        self.assertAlmostEqual(bigger['ideal_motor_current_A'],2*one['ideal_motor_current_A'])
        self.assertFalse(bigger['necessary_conditions_pass'])

    def test_limiter_tolerance_intersection_and_boundaries(self):
        p=Inputs(limiter_fractional_tolerance=.2);r=assess(p);low,high=r['limiter_nominal_interval_Nm']
        self.assertAlmostEqual(low*.8,r['drum_torque_Nm'])
        self.assertLessEqual(high*1.2,p.gearbox_duty_torque_Nm+1e-12)
        self.assertIsNone(assess(replace(p,limiter_max_setting_Nm=20))['limiter_nominal_interval_Nm'])
        zero=assess(replace(p,limiter_fractional_tolerance=0.))
        self.assertEqual(zero['limiter_nominal_interval_Nm'][0],zero['drum_torque_Nm'])

    def test_heavier_gearbox_is_not_free_capacity(self):
        r=assess(Inputs(gearbox_kg=8.8,gearbox_duty_torque_Nm=280.))
        self.assertAlmostEqual(r['carried_mass_kg'],41.36)
        self.assertFalse(r['checks']['carried_mass']);self.assertFalse(r['necessary_conditions_pass'])

    def test_invalid_inputs_fail_closed(self):
        for key,value in [('person_kg',math.nan),('ratio',0),('drives',True),('supported_lines',3),('efficiency',1.1),('angle_from_vertical_deg',90),('limiter_fractional_tolerance',1),('upward_acceleration_m_s2',-1),('motor_kg',-1)]:
            with self.subTest(key=key),self.assertRaises(ValueError):replace(Inputs(),**{key:value})

    def test_efficiency_and_acceleration_are_not_ignored(self):
        p=Inputs();r=assess(p)
        self.assertAlmostEqual(assess(replace(p,efficiency=.425))['ideal_motor_current_A'],2*r['ideal_motor_current_A'])
        self.assertGreater(assess(replace(p,upward_acceleration_m_s2=2))['line_force_N'],r['line_force_N'])


if __name__=='__main__':unittest.main()
