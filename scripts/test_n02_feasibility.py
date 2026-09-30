import unittest,math
from dataclasses import replace
from scripts.n02_feasibility import ROOT,Design,assess,inventory,brakes,phase_energy_screen


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.spec=brakes.parse((ROOT/'simulation/configs/pfs47-catalogue-screen.json').read_bytes())[0]
    def test_inventory_closes_and_mass_feedback(self):
        a=assess(Design(),self.spec);b=assess(Design(calipers_per_drive=2),self.spec)
        self.assertAlmostEqual(sum(a['mass_inventory_kg'].values()),a['equipment_mass_kg'])
        self.assertAlmostEqual(b['line_force_N']-a['line_force_N'],2*self.spec.mass_kg*10.31)
    def test_angle_and_sharing(self):
        a=assess(Design(),self.spec);b=assess(Design(),self.spec,angle_deg=60,lines=2)
        self.assertAlmostEqual(a['line_force_N'],b['line_force_N'])
    def test_ballistic_vertical_limit(self):
        a=assess(Design(),self.spec)
        self.assertAlmostEqual(a['minimum_vacuum_ballistic_speed_m_s'],math.sqrt(2*9.81*8))
    def test_no_hidden_rope_double_count(self):
        a=assess(Design(),self.spec)
        for s in a['samples']:
            self.assertAlmostEqual(s['launch_kinetic_envelope_J']-s['launch_state_kinetic_J'],.5*.015*s['deployed_m']*15**2)
    def test_brake_mass_stationary_disc_mass_rotating(self):
        a=assess(Design(),self.spec);b=assess(Design(calipers_per_drive=2),self.spec)
        self.assertEqual(a['samples'][0]['output_inertia_kg_m2'],b['samples'][0]['output_inertia_kg_m2'])
    def test_launch_tail_work(self):
        a=assess(Design(),self.spec);b=assess(Design(tail_launch_N=40),self.spec)
        self.assertAlmostEqual(b['samples'][0]['declared_path_dissipation_J']-a['samples'][0]['declared_path_dissipation_J'],320.)
        for r in (a,b):
            s=r['samples'][0]
            self.assertEqual(s['launch_phase_screen_J'],max(s['launch_state_kinetic_J'],s['endpoint_projectile_potential_J']+s['declared_path_dissipation_J']))
    def test_motor_energy_identity(self):
        d=Design();a=assess(d,self.spec)
        for s in a['samples']:
            input_power=s['current_A']*s['voltage_V']
            self.assertAlmostEqual(input_power,a['line_force_N']*.5+s['gear_loss_W']+s['copper_W'])
    def test_smaller_disc_less_launch_energy(self):
        a=assess(Design(architecture='traction_capstan',disc_m=.1524),self.spec)
        b=assess(Design(architecture='traction_capstan',disc_m=.2032),self.spec)
        self.assertLess(a['samples'][0]['launch_state_kinetic_J'],b['samples'][0]['launch_state_kinetic_J'])
    def test_low_friction_rejects_traction(self):
        a=assess(Design(architecture='traction_capstan'),self.spec,mu=.08)
        self.assertFalse(a['checks']['retention'])
    def test_no_physical_pass(self):self.assertFalse(assess(Design(),self.spec)['physical_feasibility_established'])
    def test_traction_retains_storage_inertia(self):
        a=assess(Design(architecture='traction_capstan'),self.spec)
        b=assess(Design(architecture='traction_capstan',dry_spool_kg=.8),self.spec)
        self.assertGreater(b['samples'][0]['launch_state_kinetic_J'],a['samples'][0]['launch_state_kinetic_J'])
    def test_bus_sag_balance(self):
        r=assess(Design(),self.spec)
        for s in r['samples']:
            v=s['bus_voltage_V'];i=s['bus_current_A']
            self.assertAlmostEqual(v,42-.105*i)
            self.assertAlmostEqual(v*i,s['electrical_power_W'])
    def test_mass_goal_not_relabelled(self):
        r=assess(Design(core_m=.04,calipers_per_drive=2),self.spec)
        self.assertFalse(r['checks']['mass_target']);self.assertFalse(r['conditional_candidate'])
        self.assertTrue(r['conditional_except_provisional_mass_goal'])
    def test_bad_inputs(self):
        for d in (Design(core_m=0),Design(launcher_work_J=float('nan')),Design(calipers_per_drive=True)):
            with self.assertRaises(ValueError):assess(d,self.spec)
    def test_capacity_rejected(self):
        with self.assertRaises(ValueError):assess(Design(width_m=.006),self.spec)

    def test_exact_slack_flight_does_not_double_count_nonconcurrent_peaks(self):
        # m=1 kg, J/r^2=1 kg, v=10 m/s: initial KE=100 J. At the
        # ballistic apex projectile PE=50 J, while the rotor still has 50 J.
        self.assertEqual(phase_energy_screen(100.,50.,0.),100.)
        self.assertEqual(phase_energy_screen(100.,50.,80.),130.)
        for bad in (-1.,float('nan'),True):
            with self.assertRaises(ValueError):phase_energy_screen(bad,50.,0.)

    def test_inventory_envelope_is_not_a_qualified_launch(self):
        r=assess(Design(),self.spec)
        self.assertIsNone(r['launch_feasible'])
        self.assertIn('hypothetical',r['launch_screen_scope'])
        self.assertNotIn('launch_lower_bound_J',r['samples'][0])
