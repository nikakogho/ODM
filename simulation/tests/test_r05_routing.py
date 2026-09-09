import math
import random
import unittest
from dataclasses import replace
from simulation.src.odm_sim.r05_routing import Rotor,Link,referred,launch_screen,holding_screen

class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.rotors=(Rotor('capstan',.00018,6500.),Rotor('gear-output',.002,3000.,2.),Rotor('motor',.001,8000.,1.))
        self.links=(Link('disconnect','capstan','gear-output',1.,False),Link('gear','gear-output','motor',16.))
    def test_open_rotor_inertia_not_e04_inertia(self):
        r=referred(self.rotors,self.links,'capstan')
        self.assertEqual(r['output_inertia_kg_m2'],.00018)
        self.assertEqual(r['disconnected_rotors'],['gear-output','motor'])
    def test_closed_inertia_and_brake(self):
        links=(replace(self.links[0],closed=True),self.links[1])
        r=referred(self.rotors,links,'capstan')
        self.assertAlmostEqual(r['output_inertia_kg_m2'],.25818)
        self.assertEqual(r['ideal_brake_capacity_nm'],18.)
    def test_lost_holding_path(self):
        r=holding_screen(self.rotors,self.links,'capstan',radius_m=.03,line_tension_n=800.)
        self.assertFalse(r['ideal_holding_possible']); self.assertEqual(r['required_torque_nm'],24.)
    def test_independent_output_brake(self):
        rotors=(replace(self.rotors[0],brake_capacity_nm=30.),*self.rotors[1:])
        self.assertTrue(holding_screen(rotors,self.links,'capstan',radius_m=.03,line_tension_n=800.)['ideal_holding_possible'])
    def test_energy_lower_bound(self):
        r=launch_screen(self.rotors,self.links,'capstan',radius_m=.03,projectile_mass_kg=.45,launcher_work_j=78.75,desired_line_speed_m_s=10.,travel_m=8.)
        self.assertAlmostEqual(r['required_energy_lower_bound_j'],32.5)
        self.assertAlmostEqual(r['ideal_speed_upper_bound_m_s'],math.sqrt(157.5/.65))
        self.assertFalse(r['physical_feasibility_established'])
    def test_tail_load_cannot_disappear(self):
        r=launch_screen(self.rotors,self.links,'capstan',radius_m=.03,projectile_mass_kg=.45,launcher_work_j=78.75,desired_line_speed_m_s=10.,travel_m=8.,tail_tension_n=40.)
        self.assertEqual(r['assumed_drag_work_j'],320.)
        self.assertFalse(r['energy_screen_passed']); self.assertEqual(r['ideal_speed_upper_bound_m_s'],0.)
    def test_speed_limit_independent_from_energy(self):
        rs=(replace(self.rotors[0],maximum_rpm=1000.),*self.rotors[1:])
        r=launch_screen(rs,self.links,'capstan',radius_m=.03,projectile_mass_kg=.45,launcher_work_j=1000.,desired_line_speed_m_s=10.,travel_m=8.)
        self.assertTrue(r['energy_screen_passed']); self.assertFalse(r['speed_screen_passed'])
    def test_reverse_gear_ratio_energy(self):
        for sign in (-1.,1.):
            links=(replace(self.links[0],closed=True),replace(self.links[1],speed_second_over_first=16*sign))
            r=referred(self.rotors,links,'capstan'); self.assertAlmostEqual(r['output_inertia_kg_m2'],.25818)
    def test_random_energy_equivalence_1000(self):
        rng=random.Random(5039)
        for _ in range(1000):
            k=rng.uniform(.1,30); w=rng.uniform(-100,100)
            links=(replace(self.links[0],closed=True),replace(self.links[1],speed_second_over_first=k))
            r=referred(self.rotors,links,'capstan')
            direct=sum(.5*x.inertia_kg_m2*(w*r['ratios'][x.name])**2 for x in self.rotors)
            self.assertAlmostEqual(direct,.5*r['output_inertia_kg_m2']*w*w,places=8)
    def test_duplicate_id_unknown_endpoint_cycles(self):
        with self.assertRaises(ValueError): referred((*self.rotors,self.rotors[0]),self.links,'capstan')
        with self.assertRaises(ValueError): referred(self.rotors,(*self.links,Link('bad','motor','missing',1.)),'capstan')
        with self.assertRaises(ValueError): referred(self.rotors,(*self.links,Link('loop','motor','capstan',1.)),'capstan')
        with self.assertRaises(ValueError): referred(self.rotors,(*self.links,Link('parallel','capstan','gear-output',1.)),'capstan')
    def test_nonfinite_and_boolean_rejected(self):
        for x in (float('nan'),float('inf'),-1.,True):
            with self.assertRaises(ValueError): Rotor('bad',x,1000.)
        with self.assertRaises(ValueError): Link('bad','a','b',0.)

if __name__=='__main__': unittest.main()
