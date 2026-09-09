import json
from pathlib import Path
import unittest
from simulation.src.odm_sim.e03_architecture import drum,screen


class ArchitectureTests(unittest.TestCase):
    def setUp(self): self.c=json.loads((Path(__file__).parents[1]/'scenarios/e03_architecture.json').read_text())
    def test_empty_full_capacity_and_inertia(self):
        args=(.03,.075,.1,.005,1.1)
        empty=drum(*args,0,.015,.003); full=drum(*args,empty['capacity_m'],.015,.003)
        self.assertEqual(empty['inertia_kg_m2'],.003); self.assertGreater(full['inertia_kg_m2'],.003)
        self.assertAlmostEqual(full['rope_mass_kg'],.015*full['capacity_m'])
        with self.assertRaises(ValueError): drum(*args,full['capacity_m']+1,.015,.003)
    def test_torque_power_identity(self):
        for arch in ('winding_drum','traction_capstan'):
            r=screen(self.c,arch,8,.5,1200); tail=40 if arch=='traction_capstan' else 0
            self.assertAlmostEqual(r['output_torque_nm']*.5/r['radius_m'],(1200-tail)*.5)
    def test_fill_changes_drum_not_capstan(self):
        for arch,changes in (('winding_drum',True),('traction_capstan',False)):
            a=screen(self.c,arch,1,.5,1200); b=screen(self.c,arch,16,.5,1200)
            self.assertEqual(a['radius_m']!=b['radius_m'],changes)
    def test_friction_uncertainty_is_not_hidden(self):
        self.assertFalse(screen(self.c,'traction_capstan',16,.5,1200,mu=.08)['loaded_motion_gates']['retention'])
        self.assertTrue(screen(self.c,'traction_capstan',16,.5,1200,mu=.12)['loaded_motion_gates']['retention'])
    def test_holding_load_is_full_tension_not_tension_difference(self):
        self.c['drive']['load_side_brake_nm']=35.
        self.assertFalse(screen(self.c,'traction_capstan',8,0,1200)['loaded_motion_gates']['holding'])
    def test_bad_inputs(self):
        for v in (True,-1,float('nan')):
            with self.assertRaises(ValueError): drum(.03,.075,.1,.005,1.1,v,.015,.003)
        with self.assertRaises(ValueError): screen(self.c,'unknown',8,1,1200)
