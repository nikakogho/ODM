from dataclasses import asdict
import json
import math
import random
import unittest
from simulation.src.odm_sim import r30_winding_inputs as m


class WindingInputsTests(unittest.TestCase):
    def test_reference_maps_one_physical_motor_inertia(self):
        t,g,row=m.models(m.reference())
        self.assertEqual(g.circuit.inertia,.0002)
        self.assertAlmostEqual(t.drive_output_referred_inertia,.06,delta=1e-15)
        self.assertEqual(t.drive_output_referred_inertia,g.circuit.inertia*g.ratio**2+g.output_inertia)
        self.assertFalse(row['hardware_predictive'])

    def test_gear_choice_propagates_and_preserves_physical_inertias(self):
        a=m.reference();a['physical']['gear_ratio']=24.
        t,g,_=m.models(a)
        self.assertAlmostEqual(t.drive_output_referred_inertia,.124)
        self.assertEqual(g.circuit.inertia,.0002);self.assertEqual(g.output_inertia,.0088)

    def test_500_random_reflected_energy_identities(self):
        rng=random.Random(30)
        for _ in range(500):
            a=m.reference();p=a['physical']
            p['gear_ratio']=rng.uniform(1,40);p['motor_axial_inertia_kg_m2']=rng.uniform(.00005,.0005)
            p['gear_output_inertia_kg_m2']=rng.uniform(.001,.02)
            t,g,_=m.models(a);omega=rng.uniform(-100,100)
            direct=.5*g.circuit.inertia*(omega*g.ratio)**2+.5*g.output_inertia*omega**2
            self.assertAlmostEqual(direct,.5*t.drive_output_referred_inertia*omega**2,delta=1e-10)

    def test_impossible_bare_motor_inertia_rejected(self):
        a=m.reference();a['physical']['motor_axial_inertia_kg_m2']=.002
        with self.assertRaisesRegex(ValueError,'mass/radius'):m.validate(a)

    def test_impossible_drum_inertia_requires_mass_revision(self):
        a=m.reference();a['transfer']['output_inertia']=.006
        with self.assertRaisesRegex(ValueError,'mass/radius'):m.validate(a)
        a['physical']['drum_hardware_mass_kg']=1.
        m.validate(a)

    def test_derived_quantities_cannot_be_overridden(self):
        for section,key in (('transfer','drive_output_referred_inertia'),('circuit','inertia')):
            a=m.reference();a[section][key]=.1
            with self.assertRaises(ValueError):m.validate(a)

    def test_strict_json_missing_fields_and_boolean_numbers(self):
        for section in m.SECTIONS:
            a=m.reference();a[section].pop(next(iter(a[section])))
            with self.assertRaises(ValueError):m.validate(a)
        for value in (math.nan,math.inf,True,-1):
            a=m.reference();a['physical']['gear_ratio']=value
            with self.assertRaises(ValueError):m.validate(a)
        with self.assertRaises(ValueError):m.parse(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):m.parse(b' '*65537)

    def test_model_and_controller_validation_is_not_bypassed(self):
        for section,key,value in (('transfer','automatic_hold_brake',1),('transfer','winding_width',0),
                                  ('circuit','motor_resistance',0),('mesh','damping_nm_s_per_rad',-1)):
            a=m.reference();a[section][key]=value
            with self.assertRaises(ValueError):m.validate(a)

    def test_roundtrip_digest_and_no_caller_mutation(self):
        a=m.reference();before=json.dumps(a,sort_keys=True)
        t,g,report=m.models(a);parsed=m.parse(json.dumps(a).encode())
        self.assertEqual(report,m.models(parsed)[2]);self.assertEqual(before,json.dumps(a,sort_keys=True))
        parsed['transfer']['winding_width']=.09
        self.assertNotEqual(report['input_sha256'],m.models(parsed)[2]['input_sha256'])

    def test_provenance_is_explicit_but_never_physical_validation(self):
        a=m.reference();a['provenance']['physical']='measured'
        self.assertFalse(m.models(a)[2]['hardware_predictive'])
        a['provenance']['physical']=''
        with self.assertRaises(ValueError):m.validate(a)

if __name__=='__main__':unittest.main()
