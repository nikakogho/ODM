import math,unittest
from dataclasses import replace
from scripts import combined_caliper_capacity as screen


class Tests(unittest.TestCase):
    def setUp(self):
        self.p=screen.drive.Inputs(other_kit_kg=8.,upward_acceleration_m_s2=0.,drum_radius_m=.055)
        self.spec=screen.brake.Caliper(.022098,.45,2.49,(0.,.003048),(2068.,1374.))
        self.kw=dict(disc_diameter_m=.254,disc_mass_kg=1.576,calipers_per_disc=2,total_pad_wear_m=.003048,friction_coefficient=.3,brake_demand_multiplier=1.25)

    def test_mass_feedback_independent_force_oracle_and_no_input_mutation(self):
        result=screen.assess(self.p,self.spec,**self.kw)
        mass=120+8+2*(4.5+2.48+1.4+1.576+2*2.49)
        self.assertAlmostEqual(result['drive']['line_force_N'],mass*9.81)
        self.assertAlmostEqual(result['drive']['drum_torque_Nm'],mass*9.81*.055)
        self.assertAlmostEqual(result['brake']['required_torque_Nm'],mass*9.81*.055*1.25)
        self.assertEqual(self.p.other_kit_kg,8.)
        self.assertTrue(result['necessary_conditions_pass']);self.assertFalse(result['hardware_ready'])

    def test_more_brake_mass_increases_load_not_just_capacity(self):
        one=screen.assess(self.p,self.spec,**{**self.kw,'calipers_per_disc':1})
        two=screen.assess(self.p,self.spec,**self.kw)
        self.assertGreater(two['drive']['drum_torque_Nm'],one['drive']['drum_torque_Nm'])
        self.assertAlmostEqual(two['brake']['nominal_torque_Nm'],2*one['brake']['nominal_torque_Nm'])

    def test_heavy_kit_and_zero_friction_are_retained_failures(self):
        heavy=screen.assess(replace(self.p,other_kit_kg=30.),self.spec,**self.kw)
        self.assertFalse(heavy['checks']['carried_mass']);self.assertFalse(heavy['necessary_conditions_pass'])
        frictionless=screen.assess(self.p,self.spec,**{**self.kw,'friction_coefficient':0.})
        self.assertFalse(frictionless['checks']['nominal_brake_demand'])

    def test_invalid_new_parameters_refused(self):
        for key,value in (('disc_mass_kg',0),('disc_mass_kg',float('nan')),('calipers_per_disc',True),('brake_demand_multiplier',.99)):
            with self.assertRaises(ValueError):screen.assess(self.p,self.spec,**{**self.kw,key:value})


if __name__=='__main__':unittest.main()
